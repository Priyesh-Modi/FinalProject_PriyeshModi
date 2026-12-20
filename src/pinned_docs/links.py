"""Turn a link into what onboarding needs: a git repository, optionally a release and a docs folder.

Understood:
  * GitHub repo links, and GitHub folder/file links:  github.com/owner/repo/tree/<ref>/<folder>   .../blob/<ref>/<file>
  * Read the Docs links:  <project>.readthedocs.io/en/<version>/...   readthedocs.org/projects/<project>/
Not understood (and not guessed): any other documentation website. A website has no release tags, can change under the quotes,
and may not match your version; give the project's repository or a Read the Docs link instead.

`resolve()` returns None for anything it does not recognise (owner/repo, a git URL, a local path), raises LinkError for a link
it recognises but cannot resolve, and never invents an answer.
"""
from __future__ import annotations

import re
import subprocess
from urllib.parse import urlparse

from .net import NetError, get_json


class LinkError(Exception):
    """A recognised link that could not be resolved; the message says why."""


_GH = re.compile(r"^https?://(?:www\.)?github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?(?:/(?P<kind>tree|blob)/(?P<rest>[^?#]+))?/?(?:[?#].*)?$")
_RTD_SUB = re.compile(r"^(?P<slug>[a-z0-9][a-z0-9-]*)\.readthedocs\.(?:io|org)$", re.I)
_VERSION = re.compile(r"^v?(\d+(?:\.\d+)*)$")
_SERIES = re.compile(r"^v?(\d+(?:\.\d+)*)\.x$", re.I)          # 3.1.x : the maintenance series
RTD_API = "https://readthedocs.org/api/v2/project/?slug={slug}"


def git_refs(url: str) -> tuple[list[str], list[str]]:
    """(tag names, branch names) of a remote."""
    r = subprocess.run(["git", "ls-remote", "--tags", "--heads", url], capture_output=True, text=True, timeout=120)
    if r.returncode: raise LinkError(f"cannot read {url}: {r.stderr.strip()[:140]}")
    tags, heads = [], []
    for line in r.stdout.splitlines():
        ref = line.split("\t")[-1]
        if ref.endswith("^{}"): continue
        if ref.startswith("refs/tags/"): tags.append(ref[10:])
        elif ref.startswith("refs/heads/"): heads.append(ref[11:])
    return tags, heads


def _github(m, refs_fn) -> dict:
    owner, repo = m["owner"], m["repo"]
    out = {"via": "GitHub link", "repo": f"{owner}/{repo}", "notes": []}
    if not m["kind"]:
        out["notes"].append("GitHub repository link")
        return out
    segs = m["rest"].strip("/").split("/")
    tags, heads = refs_fn(f"https://github.com/{owner}/{repo}.git")
    ref = kind = None
    for i in range(len(segs), 0, -1):          # longest match: a branch may contain slashes (release/3.x)
        cand = "/".join(segs[:i])
        if cand in tags: ref, kind, path = cand, "tag", segs[i:]; break
        if cand in heads: ref, kind, path = cand, "branch", segs[i:]; break
    if ref is None:
        raise LinkError(f"the link names a ref ({segs[0]!r} ...) that is neither a tag nor a branch of {owner}/{repo}; "
                        f"give owner/repo, or a link whose ref exists")
    if kind == "tag":
        out["tag"] = ref; out["notes"].append(f"the link points at release tag {ref}, so that release is used")
    else:
        out["branch"] = ref
        out["notes"].append(f"the link points at branch '{ref}', which is not a release; the latest release tag is used instead (if the repository has no releases, the docs are pinned to that branch's current commit and labelled as a snapshot)")
    if path:
        if m["kind"] == "blob": path = path[:-1]            # a file link: its folder
        if path:
            out["docs"] = "/".join(path)
            out["notes"].append(f"docs folder taken from the link: {out['docs']}")
    return out


def _slug_from(parsed) -> tuple[str | None, list[str]]:
    host, segs = (parsed.hostname or "").lower(), [s for s in parsed.path.split("/") if s]
    m = _RTD_SUB.match(host)
    if m and host not in ("readthedocs.org", "app.readthedocs.org", "www.readthedocs.org"): return m["slug"], segs
    if host in ("readthedocs.org", "app.readthedocs.org", "www.readthedocs.org") and len(segs) >= 2 and segs[0] == "projects": return segs[1], segs[2:]
    return None, segs


def _readthedocs(parsed, fetch) -> dict | None:
    slug, segs = _slug_from(parsed)
    if slug is None: return None
    try:
        data = fetch(RTD_API.format(slug=slug))
    except NetError as e:
        raise LinkError(f"could not ask Read the Docs about {slug!r} ({e}); this is a failed lookup, not proof the project does not exist")
    results = data.get("results") or []
    if not results:
        raise LinkError(f"Read the Docs has no project named {slug!r}. (Sites on a custom domain, such as docs.example.org, cannot be resolved this way: give the project's GitHub repo.)")
    proj = results[0]
    if proj.get("repo_type") != "git" or not proj.get("repo"):
        raise LinkError(f"the Read the Docs project {slug!r} is not backed by a git repository ({proj.get('repo_type')!r})")
    repo = re.sub(r"\.git$", "", proj["repo"].rstrip("/"))
    gh = re.match(r"^https?://(?:www\.)?github\.com/([\w.-]+/[\w.-]+)$", repo)
    out = {"via": "Read the Docs link", "repo": gh.group(1) if gh else proj["repo"], "notes": [f"Read the Docs project '{slug}' is built from {repo}"]}
    version = segs[1] if len(segs) >= 2 and re.fullmatch(r"[a-z]{2}(?:[-_][A-Za-z]+)?", segs[0]) else (segs[0] if segs else None)
    if version:
        v, s = _VERSION.match(version), _SERIES.match(version)
        if v: out["version"] = v.group(1); out["notes"].append(f"the link's version {version} selects that release")
        elif s: out["version_prefix"] = s.group(1); out["notes"].append(f"the link's version {version} selects the newest release in that series")
        elif version in ("latest", "stable"): out["notes"].append(f"'{version}' on Read the Docs is not a fixed release; the latest release tag is used")
        else: out["notes"].append(f"the link's version '{version}' is not a release number; the latest release tag is used")
    return out


def resolve(spec: str, refs_fn=git_refs, fetch=get_json) -> dict | None:
    """None if `spec` is not a link we translate (owner/repo, git URL, local path). Otherwise a dict with
    via, repo (owner/repo or URL), notes, and optionally tag | version | version_prefix | docs."""
    if not re.match(r"^https?://", spec): return None
    parsed = urlparse(spec)
    m = _GH.match(spec)
    if m: return _github(m, refs_fn)
    rtd = _readthedocs(parsed, fetch)
    return rtd
