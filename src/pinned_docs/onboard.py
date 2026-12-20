"""Onboard a library automatically: resolve a stable tag, find its docs folder, sparse-clone, sanity-check, register.

Scope, stated plainly: this works for a library whose docs are TEXT FILES (.md .mdx .rst .adoc .txt) or Jupyter
notebooks (.ipynb: cell sources only, outputs ignored) in a git repo at a release tag. It does not read docs generated
from code (rustdoc, Javadoc, typedoc) or websites. When it cannot find usable docs it REFUSES with a reason and registers nothing; it never guesses.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path, PurePosixPath

from .links import LinkError, resolve as resolve_link
from .net import NetError, NotFound, get_json
from .snapshot import DOC_SUFFIXES, SnapshotError, autodoc_share, content_notes, load_snapshot, manifest
from .versions import detect, lookup

STRICT_TAG = re.compile(r"^refs/tags/(?:v|rel_)?(\d+(?:[._]\d+)+)$")            # 1.2.3  v1.2.3  rel_2_1_10
# monorepo-style: svelte@5.1.2  axum-v0.8.4  name-1.2.3 (the prefix must be the repo's own name to count)
PREFIXED_TAG = re.compile(r"^refs/tags/(?P<prefix>[A-Za-z][A-Za-z0-9_.]*?)(?:[-_@]v?)(?P<ver>\d+(?:[._]\d+)+)$")
DOCNAMES = {"docs", "doc", "documentation", "guide", "guides", "manual", "handbook", "reference", "content", "website", "site"}
SKIP_PARTS = {"node_modules", "vendor", "third_party", "tests", "test", "__tests__", "examples", "example", "samples",
              "fixtures", "i18n", "locales", "translations", ".github", "changelog", "changelogs", "blog", "_build",
              "build", "dist", "_static", "_templates"}
SKIP_FILES = {"changelog", "changes", "history", "news", "license", "licence", "contributing", "code_of_conduct",
              "security", "authors", "notice", "readme"}
LANG = re.compile(r"^[a-z]{2}([-_][A-Za-z]{2,4})?$")
MIN_PAGES, MIN_WORDS = 5, 5000
MAX_DOCS_DEPTH = 3   # deepest registered docs folder is axum/src/docs (3); react's compiler/packages/.../docs/passes (5) was an internal folder
PERIPHERAL = {"tutorial", "tutorials", "examples", "example", "blog", "playground", "demo", "demos", "community", "showcase", "faq"}
UNSUPPORTED = {".org", ".textile"}


class OnboardError(Exception):
    """A refusal with a human-readable reason. Nothing is registered when this is raised."""


def repo_url(spec: str) -> str:
    if os.path.exists(spec) or "://" in spec or spec.startswith("git@"):
        return spec
    m = re.fullmatch(r"([\w.-]+)/([\w.-]+?)(?:\.git)?", spec)
    if not m:
        raise OnboardError(f"cannot read repository spec {spec!r}; use owner/repo, a git URL, or a local path")
    return f"https://github.com/{m.group(1)}/{m.group(2)}.git"


MIN_EXAMPLE_REFS = 5


def _git(*args: str, cwd=None, timeout=900) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout)


def _key(v: str) -> tuple:
    return tuple(int(x) for x in re.split(r"[._]", v))


def pick_tag(refs: list[str], repo_name: str | None = None) -> tuple[str, str]:
    """Latest stable release tag as (tag, how). A project can change its tag scheme (svelte: v3.x, then svelte@5.x;
    axum: v0.4, then axum-v0.8), so a plain-pattern 'latest' can be years stale. So: take the highest version across
    plain tags AND tags prefixed with the repo's own name; ignore tags prefixed with some other package's name
    (pydantic's core-v2.50 is pydantic-core, not pydantic). `how` says which scheme won."""
    strict = prefixed = other = None
    for ref in refs:
        ref = ref[:-3] if ref.endswith("^{}") else ref
        m = STRICT_TAG.match(ref)
        if m:
            k = _key(m.group(1))
            if strict is None or k > strict[0]: strict = (k, ref[len("refs/tags/"):])
            continue
        m = PREFIXED_TAG.match(ref)
        if m:
            k = _key(m.group("ver")); tag = ref[len("refs/tags/"):]
            if repo_name and m.group("prefix").lower() == repo_name.lower():
                if prefixed is None or k > prefixed[0]: prefixed = (k, tag)
            elif other is None or k > other[0]: other = (k, tag)
    cands = [(strict, "strict"), (prefixed, "repo-name-prefix")]
    cands = [(c, h) for c, h in cands if c]
    if cands:
        (k, tag), how = max(cands, key=lambda x: x[0][0])
        return tag, how
    if other: return other[1], "other-prefix-unverified"
    raise OnboardError("no stable release tag found (looked for 1.2.3, v1.2.3, rel_1_2_3, <repo>-1.2.3, <repo>@1.2.3); pass --tag, or, for a docs-only repository "
                       "with no releases, --ref <branch> to pin the docs to that branch's current commit (a dated snapshot, NOT a release)")


def list_refs(url: str) -> list[str]:
    r = _git("ls-remote", "--tags", url)
    if r.returncode:
        hint = ("" if not url.startswith("http") or url.endswith(".git") or "github.com" in url else
                " If this is a documentation website rather than a git repository, give the project's GitHub repo (owner/repo), "
                "a GitHub folder link, or a Read the Docs link instead: a website has no release tags to pin to.")
        raise OnboardError(f"cannot read tags from {url}: {r.stderr.strip()[:160]}{hint}")
    return [line.split("\t")[1] for line in r.stdout.splitlines() if "\t" in line]


def list_files(url: str, tag: str | None) -> list[str]:
    """Every path in the repo at `tag` (None = the default branch), without downloading file contents (blobless, no checkout)."""
    tmp = tempfile.mkdtemp(prefix="pd-tree-")
    try:
        r = _git("clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", *(["--branch", tag] if tag else []), url, tmp)
        if r.returncode:
            raise OnboardError(f"cannot clone {url} at {tag}: {r.stderr.strip()[:160]}")
        out = _git("ls-tree", "-r", "--name-only", "HEAD", cwd=tmp)
        return out.stdout.splitlines()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _is_doc_file(p: str, suffixes) -> bool:
    pp = PurePosixPath(p)
    if pp.suffix.lower() not in suffixes: return False
    if any(part.lower() in SKIP_PARTS for part in pp.parts[:-1]): return False
    if pp.stem.lower() in SKIP_FILES: return False
    return len(pp.parts) > 1


def _drop_translations(files: list[str]) -> list[str]:
    """A folder with >=3 language-code subfolders is a translation container. Translations are dropped if an 'en' sibling
    exists (keep only 'en') or if other, non-language docs sit alongside (axios keeps English at the root, es/fr/zh beside it)."""
    kids: dict[str, set[str]] = {}
    for p in files:
        parts = PurePosixPath(p).parts
        for i in range(len(parts) - 1):
            kids.setdefault("/".join(parts[:i]), set()).add(parts[i])
    drop_in = set()
    for d, ks in kids.items():
        langs = {k for k in ks if LANG.match(k)}
        if len(langs) < 3: continue
        others = [p for p in files if p.startswith((d + "/") if d else "")
                  and not (len(PurePosixPath(p).parts) > len(PurePosixPath(d).parts if d else ()) and LANG.match(PurePosixPath(p).parts[len(PurePosixPath(d).parts) if d else 0]))]
        if "en" in ks or others: drop_in.add(d)
    if not drop_in: return files
    keep = []
    for p in files:
        parts = PurePosixPath(p).parts
        bad = any("/".join(parts[:i]) in drop_in and LANG.match(parts[i]) and parts[i] != "en" for i in range(len(parts) - 1))
        if not bad: keep.append(p)
    return keep


def choose_docs(files: list[str]) -> dict:
    """Pick the docs folder and suffixes. Raises OnboardError (with the reason) if nothing credible is found."""
    cand = _drop_translations([f for f in files if _is_doc_file(f, set(DOC_SUFFIXES) | {".txt", ".ipynb"})])
    count: Counter = Counter()
    for p in cand:
        parts = PurePosixPath(p).parts[:-1]
        for i, part in enumerate(parts):
            if part.lower() in DOCNAMES: count["/".join(parts[: i + 1])] += 1
    if not count:  # no folder is called docs/doc/...: accept a top-level folder that is mostly documents
        for p in cand: count[PurePosixPath(p).parts[0]] += 1
        count = Counter({k: v for k, v in count.items() if v >= 10})
    unsupported = [f for f in files if PurePosixPath(f).suffix.lower() in UNSUPPORTED
                   and any(part.lower() in DOCNAMES for part in PurePosixPath(f).parts[:-1])
                   and not any(part.lower() in SKIP_PARTS for part in PurePosixPath(f).parts[:-1])]
    if len(unsupported) >= 10 and len(unsupported) >= len(cand):
        kinds = sorted({PurePosixPath(f).suffix.lower() for f in unsupported})
        raise OnboardError(f"the documentation here is mostly {', '.join(kinds)} ({len(unsupported)} files vs {len(cand)} readable ones); "
                           f"that format is not supported yet, so nothing was registered")
    if not count:
        raise OnboardError("no docs folder found (no docs/, doc/, documentation/ ... holding text files, and no top-level folder "
                           "with 10+ documents). The docs may be generated from code, in another repository, or in an unsupported format.")
    ranked = sorted(count.items(), key=lambda kv: (-kv[1], len(kv[0])))
    top, steps = ranked[0][0], []
    while True:   # descend into a child folder that holds >=90% of the files (doc -> doc/source, docs -> docs/en/docs)
        under = [p for p in cand if p.startswith(top + "/")]
        child = Counter(PurePosixPath(p).parts[len(PurePosixPath(top).parts)] for p in under if len(PurePosixPath(p).parts) > len(PurePosixPath(top).parts) + 1)
        if not child: break
        name, n = child.most_common(1)[0]
        if n / max(1, len(under)) < 0.9 or name.lower() in PERIPHERAL: break   # never narrow the docs to a tutorials/examples folder
        top = f"{top}/{name}"; steps.append(top)
    if len(PurePosixPath(top).parts) > MAX_DOCS_DEPTH:
        raise OnboardError(f"the only documentation-like folder found is {top!r}, nested {len(PurePosixPath(top).parts)} levels deep inside a sub-package; "
                           f"that looks like an internal folder, not the project's documentation (React's real docs, for example, live in another repository). "
                           f"If you know the docs folder, give it with --docs")
    files_in = [p for p in cand if p.startswith(top + "/")]
    sfx = Counter(PurePosixPath(p).suffix.lower() for p in files_in)
    total = sum(sfx.values())
    chosen = [s for s, n in sfx.items() if n >= 5 and n / total >= 0.10 and (s != ".txt" or n / total >= 0.5)]
    if not chosen:
        raise OnboardError(f"found a docs-like folder {top!r} but no document type is common enough in it ({dict(sfx)})")
    return {"docs": top, "suffixes": sorted(chosen), "files": len(files_in), "candidates": ranked[:3], "descended": steps,
            "suffix_counts": dict(sfx)}


def _pypi_name(names: list[str], version: str) -> tuple[str | None, str | None]:
    """(package name, None) if PyPI has one of `names` at `version`; (None, reason) otherwise. A failed lookup is reported
    as a failure, not as "no such package": they used to be confused."""
    from .coderun import pip_version
    version = pip_version(version) or version
    uniq = list(dict.fromkeys(x.lower() for x in names)); failure = None
    for n in uniq:
        try:
            get_json(f"https://pypi.org/pypi/{n}/{version}/json"); return n, None
        except NotFound: continue
        except NetError as e: failure = str(e)
    return None, (f"the PyPI lookup failed ({failure})" if failure else f"no PyPI package named {' or '.join(uniq)} at version {version}")


def tag_for_prefix(refs: list[str], prefix: str, repo_name: str | None = None) -> str | None:
    """The newest release tag inside a series: prefix '3.1' selects 3.1.9 over 3.0.6 and 3.2.0."""
    want = _key(prefix); best = None
    for ref in refs:
        ref = ref[:-3] if ref.endswith("^{}") else ref
        sm, pm = STRICT_TAG.match(ref), PREFIXED_TAG.match(ref)
        k = _key(sm.group(1)) if sm else (_key(pm.group("ver")) if pm and repo_name and pm.group("prefix").lower() == repo_name.lower() else None)
        if k and k[: len(want)] == want and (best is None or k > best[0]): best = (k, ref[len("refs/tags/"):])
    return best[1] if best else None


def _tag_from_link(ln: dict, refs: list[str], base: str) -> str | None:
    """The release a link asks for, or None if it asks for 'the latest'. Raises OnboardError if it names one that does not exist."""
    if ln.get("tag"): return ln["tag"]
    if ln.get("version"):
        t = tag_for_version(refs, ln["version"], base)
        if t is None: raise OnboardError(f"the link names version {ln['version']}, but {base} has no release tag for it")
        return t
    if ln.get("version_prefix"):
        t = tag_for_prefix(refs, ln["version_prefix"], base)
        if t is None: raise OnboardError(f"the link names the {ln['version_prefix']}.x series, but {base} has no release tag in it")
        return t
    return None


def onboard(spec: str, root: Path, name: str | None = None, tag: str | None = None, docs: str | None = None,
            suffixes: list[str] | None = None, use_pypi: bool = True, force: bool = False, ref: str | None = None) -> dict:
    """Detect, fetch, sanity-check, and register. Returns a summary dict; raises OnboardError to refuse.
    `ref` pins the docs to the CURRENT COMMIT of a branch ("HEAD" = the default branch) for repositories with no release tags
    (docs-only repos such as a website's source). That is a dated snapshot, not a release, and is recorded and labelled as one."""
    ln = None
    try: ln = resolve_link(spec)
    except LinkError as e: raise OnboardError(str(e))
    if ln:
        spec = ln["repo"]; docs = docs or ln.get("docs")
    url = repo_url(spec)
    name = (name or re.sub(r"\.git$", "", url.rstrip("/").split("/")[-1])).lower()
    reg_path, lock_path = root / "data/libraries.json", root / "data/libraries.lock.json"
    registry = json.load(open(reg_path)) if reg_path.exists() else {"libraries": []}
    if any(l["name"] == name for l in registry["libraries"]) and not force:
        raise OnboardError(f"{name!r} is already registered; use --name to register another version, or --force to replace it")
    how = "given"
    if ref and tag: raise OnboardError("--ref (pin to a commit) and --tag (pin to a release) cannot be combined")
    if ref: how = "commit"
    elif not tag:
        refs, base = list_refs(url), url.rstrip("/").split("/")[-1].removesuffix(".git")
        tag = _tag_from_link(ln, refs, base) if ln else None
        if tag: how = "from link"
        else:
            try: tag, how = pick_tag(refs, base)
            except OnboardError:
                if ln and ln.get("branch"): ref, how = ln["branch"], "commit (from link)"      # the link itself names a branch of a release-less repo
                else: raise
    checkout = (None if ref in (None, "HEAD", "default") else ref) if ref else tag
    if docs:
        pick = {"docs": docs.strip("/"), "suffixes": suffixes or list(DOC_SUFFIXES), "files": None, "candidates": [], "descended": [],
                "suffix_counts": {}}
    else:
        pick = choose_docs(list_files(url, checkout))
        if suffixes: pick["suffixes"] = suffixes
    dest = root / "data/snapshots" / name
    if dest.exists(): shutil.rmtree(dest)
    try:
        r = _git("clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", *(["--branch", checkout] if checkout else []), url, str(dest))
        if r.returncode: raise OnboardError(f"clone failed: {r.stderr.strip()[:160]}")
        commit_info = {}
        if ref:
            sha = _git("rev-parse", "HEAD", cwd=dest).stdout.strip()
            when = _git("log", "-1", "--format=%cI", cwd=dest).stdout.strip()
            label = checkout or _git("rev-parse", "--abbrev-ref", "HEAD", cwd=dest).stdout.strip()
            tag = f"{label}@{sha[:7]}"
            commit_info = {"pinned_to": "commit", "ref": label, "commit": sha, "commit_date": when}
        r = _git("sparse-checkout", "set", pick["docs"], cwd=dest)
        if r.returncode: raise OnboardError(f"sparse checkout failed: {r.stderr.strip()[:160]}")
        try:
            m = manifest(dest, pick["docs"], tuple(pick["suffixes"]))
        except SnapshotError as e:
            raise OnboardError(f"nothing readable at {pick['docs']!r} with {pick['suffixes']}: {e}")
        if m["pages"] < MIN_PAGES or m["words"] < MIN_WORDS:
            raise OnboardError(f"refused: {pick['docs']!r} holds only {m['pages']} pages / {m['words']} words "
                               f"(minimum {MIN_PAGES} pages and {MIN_WORDS} words); too small to answer from")
    except Exception:
        shutil.rmtree(dest, ignore_errors=True); raise
    if ref: pip, pip_note = None, "docs are pinned to a commit, not a release, so there is no package version to match"
    else: pip, pip_note = _pypi_name([name.split("@")[0], url.rstrip("/").split("/")[-1].removesuffix(".git")], tag) if use_pypi else (None, "skipped (--no-pypi)")
    entry = {"name": name, "repo": spec, "docs": pick["docs"], "tag": tag, **commit_info}
    if pick["suffixes"] != list(DOC_SUFFIXES): entry["suffixes"] = pick["suffixes"]
    if pip: entry["pip"] = pip
    registry["libraries"] = [l for l in registry["libraries"] if l["name"] != name] + [entry]
    reg_path.write_text(json.dumps(registry, indent=1))
    lock = json.load(open(lock_path)) if lock_path.exists() else {"libraries": []}
    lock["libraries"] = [l for l in lock["libraries"] if l["name"] != name] + [{**entry, "status": "ok", "manifest": m}]
    lock_path.write_text(json.dumps(lock, indent=2))
    loaded = load_snapshot(dest, pick["docs"], tuple(pick["suffixes"]))
    ad = autodoc_share(loaded)
    return {"content_notes": content_notes(loaded), "name": name, "tag": tag, "tag_how": how, "pip": pip, "pip_note": pip_note, "manifest": m, "autodoc": ad, "link": ln, **commit_info, **pick}


def _padded(v: tuple) -> tuple:
    return tuple(v) + (0,) * (3 - len(v)) if len(v) < 3 else tuple(v)


def tag_for_version(refs: list[str], version: str, repo_name: str | None = None) -> str | None:
    """The release tag whose version equals `version` (2.0 equals 2.0.0), among plain tags and tags prefixed with the repo's own name."""
    m = re.search(r"\d+(?:\.\d+)*", version)
    if not m: return None
    want = _padded(_key(m.group(0)))
    for ref in refs:
        ref = ref[:-3] if ref.endswith("^{}") else ref
        sm, pm = STRICT_TAG.match(ref), PREFIXED_TAG.match(ref)
        if sm and _padded(_key(sm.group(1))) == want: return ref[len("refs/tags/"):]
        if pm and repo_name and pm.group("prefix").lower() == repo_name.lower() and _padded(_key(pm.group("ver"))) == want:
            return ref[len("refs/tags/"):]
    return None


def looks_like_repo(spec: str) -> bool:
    """owner/repo, a git URL, or a local path. A bare name such as 'django' is NOT accepted: it cannot be mapped to a repository reliably."""
    return bool(re.fullmatch(r"[\w.-]+/[\w.-]+", spec)) or "://" in spec or spec.startswith("git@") or os.path.exists(spec)


def auto_onboard(spec: str, root: Path, project: str | Path | None = None, use_pypi: bool = True, ref: str | None = None) -> dict:
    """Onboard `spec` (owner/repo, a git URL, a GitHub folder link or a Read the Docs link) for an `ask`. Reuses an existing
    registration. A release named by the link wins; otherwise with `project` it pins the release the project uses (when its
    files give an exact version); with only a version range, or no project, it uses the latest tag and says so."""
    ln, link_notes = None, []
    try: ln = resolve_link(spec)
    except LinkError as e: raise OnboardError(str(e))
    if ln: spec = ln["repo"]; link_notes = list(ln["notes"])
    url = repo_url(spec)
    base = url.rstrip("/").split("/")[-1].removesuffix(".git")
    if ref:                       # docs-only repository, pinned to a branch's current commit; reused until `add --force` refreshes it
        reg_path = root / "data/libraries.json"
        if reg_path.exists():
            for l in json.load(open(reg_path))["libraries"]:
                if l["name"] == base.lower() and l.get("pinned_to") == "commit" and l.get("ref") == (ref if ref not in ("HEAD", "default") else l.get("ref")):
                    lock = {x["name"]: x for x in json.load(open(root / "data/libraries.lock.json"))["libraries"]}
                    if base.lower() in lock and lock[base.lower()].get("status") == "ok":
                        return {"name": base.lower(), "tag": l["tag"], "reused": True, "note": "reusing the earlier snapshot; `pinned-docs add ... --ref ... --force` takes a fresh one",
                                "tag_how": "commit", "manifest": lock[base.lower()]["manifest"], "docs": l["docs"], "suffixes": l.get("suffixes", list(DOC_SUFFIXES)),
                                "files": None, "candidates": [], "descended": [], "pip": None, "link": ln, "link_notes": link_notes,
                                "pinned_to": "commit", "ref": l.get("ref"), "commit": l.get("commit"), "commit_date": l.get("commit_date")}
        r = onboard(spec, root, name=base.lower(), docs=ln.get("docs") if ln else None, use_pypi=False, ref=ref)
        return {**r, "link": ln, "reused": False, "note": f"docs pinned to commit {r['commit'][:7]} of '{r['ref']}' ({r['commit_date'][:10]}): a snapshot, NOT a release", "link_notes": link_notes}
    refs = list_refs(url)
    try: latest, how = pick_tag(refs, base)
    except OnboardError:
        if ln and ln.get("branch"):       # the link names a branch of a repository with no releases
            r = onboard(spec, root, name=base.lower(), docs=ln.get("docs"), use_pypi=False, ref=ln["branch"])
            return {**r, "link": ln, "reused": False, "note": f"the repository has no release tags, so the docs are pinned to commit {r['commit'][:7]} of '{r['ref']}' ({r['commit_date'][:10]}): a snapshot, NOT a release", "link_notes": link_notes}
        raise
    tag, name, note = latest, base.lower(), ""
    linked = _tag_from_link(ln, refs, base) if ln else None
    if linked:
        tag = linked
        ver = (re.search(r"\d+(?:\.\d+)*", linked) or [linked])[0]
        if tag != latest: name = f"{base}@{ver}".lower()
        note = "release chosen by the link"
    elif project:
        found = lookup(detect(project), [base, spec])
        if found and found["kind"] in ("resolved", "pinned"):
            t = tag_for_version(refs, found["version"], base)
            if t is None:
                raise OnboardError(f"your project uses {base} {found['version']} ({found['source']}), but no release tag for that version was found "
                                   f"(latest is {latest}); pass --tag yourself with `pinned-docs add`")
            if t != latest: tag, name = t, f"{base}@{found['version']}".lower()
            note = f"pinned to {t}, the version your project uses ({found['source']})"
        elif found:
            note = f"your project allows {found['version']!r}, which does not say which version you use; using the latest tag {latest}"
        else:
            note = f"{base} is not listed in your project's dependency files; using the latest tag {latest}"
    docs_override = ln.get("docs") if ln else None
    reg_path = root / "data/libraries.json"
    if reg_path.exists():
        for l in json.load(open(reg_path))["libraries"]:
            if l["name"] == name and l.get("tag") == tag and (not docs_override or l["docs"] == docs_override):
                lock = {x["name"]: x for x in json.load(open(root / "data/libraries.lock.json"))["libraries"]}
                if name in lock and lock[name].get("status") == "ok":
                    return {"name": name, "tag": tag, "reused": True, "note": note, "tag_how": how, "manifest": lock[name]["manifest"], "docs": l["docs"],
                            "suffixes": l.get("suffixes", list(DOC_SUFFIXES)), "files": None, "candidates": [], "descended": [], "pip": l.get("pip"),
                            "link": ln, "link_notes": link_notes}
    r = onboard(spec, root, name=name, tag=tag if tag != latest else None, docs=docs_override, use_pypi=use_pypi)
    return {**r, "link": ln, "reused": False, "note": note, "link_notes": link_notes}      # onboard() saw a plain owner/repo, so restore the link info


def add_examples(name: str, folder: str | None = None, root: Path | None = None) -> dict:
    """Fetch the folder of example files that a registered library's docs include from outside the docs folder, and record it.
    With no folder, the one most referenced by include directives is used, if at least MIN_EXAMPLE_REFS refer to it and it exists."""
    from .snapshot import included_dirs, load_snapshot, load_examples
    root = root or Path(__file__).resolve().parents[2]
    reg_path, lock_path = root / "data/libraries.json", root / "data/libraries.lock.json"
    registry, lock = json.load(open(reg_path)), json.load(open(lock_path))
    entry = next((l for l in registry["libraries"] if l["name"] == name), None)
    if entry is None: raise OnboardError(f"{name!r} is not registered")
    dest = root / "data/snapshots" / name
    cands = included_dirs(load_snapshot(dest, entry["docs"], tuple(entry.get("suffixes", DOC_SUFFIXES))))
    if folder is None:
        good = [(d, n) for d, n in cands.items() if n >= MIN_EXAMPLE_REFS]
        if not good: raise OnboardError(f"no folder outside the docs is referenced at least {MIN_EXAMPLE_REFS} times by include directives (found: {cands or 'none'}); pass the folder explicitly")
        folder = good[0][0]
    r = _git("sparse-checkout", "add", folder, cwd=dest)
    if r.returncode: raise OnboardError(f"sparse checkout of {folder!r} failed: {r.stderr.strip()[:160]}")
    files = load_examples(dest, [folder])
    if not files: raise OnboardError(f"{folder!r} holds no readable example files")
    for reg in (registry, lock):
        for l in reg["libraries"]:
            if l["name"] == name: l["examples"] = [folder]
    reg_path.write_text(json.dumps(registry, indent=1)); lock_path.write_text(json.dumps(lock, indent=2))
    return {"name": name, "folder": folder, "references": cands.get(folder, 0), "files": len(files), "words": sum(len(t.split()) for t in files.values())}
