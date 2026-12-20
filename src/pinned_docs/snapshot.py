"""Load a docs snapshot (a directory of Markdown) and describe it in a manifest.

Every number in the manifest is computed here from the files on disk.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path


DOC_SUFFIXES = (".md", ".mdx", ".rst", ".adoc", ".asciidoc")  # the DEFAULT; docs generated from code are not read
NOTEBOOK_SUFFIX = ".ipynb"        # read only when a library is registered with it (onboarding does that when notebooks make up the docs)
MAX_NOTEBOOK_BYTES = 20_000_000   # bigger ones are almost all embedded output


class SnapshotError(Exception):
    pass


def _git(root: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                             text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def ipynb_to_text(raw: str) -> str | None:
    """A Jupyter notebook as text: markdown cells as written, code cells as fenced code blocks, in order. OUTPUTS ARE IGNORED
    (results, not documentation; they can be huge or embedded images). A quote is therefore verified against this cell-source
    text, not against the raw JSON bytes (where newlines and quotes are escaped). None if the file is not a readable notebook."""
    try: nb = json.loads(raw)
    except (json.JSONDecodeError, RecursionError): return None
    if not isinstance(nb, dict): return None
    cells = nb.get("cells")
    if cells is None and isinstance(nb.get("worksheets"), list) and nb["worksheets"]:      # nbformat 3
        cells = nb["worksheets"][0].get("cells")
    if not isinstance(cells, list): return None
    meta = nb.get("metadata") or {}
    lang = ((meta.get("kernelspec") or {}).get("language") or (meta.get("language_info") or {}).get("name") or "python")
    parts = []
    for c in cells:
        if not isinstance(c, dict): continue
        src = c.get("source", c.get("input", ""))
        text = "".join(src) if isinstance(src, list) else str(src)
        if not text.strip(): continue
        parts.append(f"```{lang}\n{text.rstrip()}\n```" if c.get("cell_type") == "code" else text.strip("\n"))
    return "\n\n".join(parts) + "\n" if parts else None


def load_snapshot(root: str | Path, docs_subdir: str = "docs", suffixes: tuple = DOC_SUFFIXES) -> dict:
    """Return {path -> text} for every .md under root/docs_subdir (paths relative to root)."""
    root = Path(root)
    docs = root / docs_subdir
    if not docs.is_dir():
        raise SnapshotError(f"no '{docs_subdir}/' directory under {root}")
    pages = {}
    for p in sorted(q for q in docs.rglob("*") if q.is_file() and q.suffix in suffixes):
        if p.suffix == NOTEBOOK_SUFFIX:
            if p.stat().st_size > MAX_NOTEBOOK_BYTES: continue
            text = ipynb_to_text(p.read_text(encoding="utf-8", errors="replace"))
            if text is None: continue                      # not a readable notebook
        else:
            text = p.read_text(encoding="utf-8", errors="replace")
        pages[p.relative_to(root).as_posix()] = text
    if not pages:
        raise SnapshotError(f"no .md/.mdx/.rst files under {docs}")
    return pages


def manifest(root: str | Path, docs_subdir: str = "docs", suffixes: tuple = DOC_SUFFIXES) -> dict:
    root = Path(root)
    pages = load_snapshot(root, docs_subdir, suffixes)
    h = hashlib.sha256()
    for path, text in pages.items():  # sorted, so the hash is stable
        h.update(path.encode()); h.update(b"\0"); h.update(text.encode()); h.update(b"\0")
    return {
        "root": root.name,
        "git_commit": _git(root, "rev-parse", "HEAD"),   # None if not a git checkout
        "git_tags_at_commit": (_git(root, "tag", "--points-at", "HEAD") or "").split() or None,
        "pages": len(pages),
        "words": sum(len(t.split()) for t in pages.values()),
        "content_sha256": h.hexdigest(),
    }


# Sphinx autodoc / autosummary and mkdocstrings pull descriptions from source-code docstrings at build time, so the text
# file holds only the directive. Pages with such directives are therefore missing the content they appear to document.
_AUTODOC = re.compile(r"^\s*(?:\.\. +auto\w+::|:::\s+[A-Za-z_]\w*(?:\.\w+)+\s*$)", re.M)   # mkdocstrings names a dotted path; VitePress containers (::: tip) do not


def autodoc_share(pages: dict[str, str]) -> dict:
    n = sum(1 for t in pages.values() if _AUTODOC.search(t))
    return {"pages_with_autodoc": n, "pages": len(pages), "share": round(n / max(1, len(pages)), 3)}


# Changelogs usually sit at the repository root, OUTSIDE the docs folder (Flask's docs/changes.rst is a one-line include of
# ../CHANGES.rst; Pydantic keeps HISTORY.md at the root). Questions like "when was X removed?" are answered there, so they
# are loaded separately: they never enter the main index, so the main corpus and its content hash are unchanged.
_CHANGELOG = re.compile(r"^(CHANGES|CHANGELOG|CHANGE_LOG|HISTORY|NEWS|RELEASES?|RELEASE[-_]NOTES|WHATS?[-_]?NEW|UPGRAD\w*)(\.[A-Za-z]+)?$", re.I)
MIN_CHANGELOG_WORDS = 100        # shorter files are pointers (SQLAlchemy's CHANGES.rst is 29 words)


def load_changelogs(root: str | Path, max_bytes: int = 5_000_000) -> dict:
    """{filename: text} for root-level changelog-like files with real content. Keys are root-relative, like page keys."""
    root = Path(root); out = {}
    if not root.is_dir(): return out
    for f in sorted(root.iterdir()):
        if not f.is_file() or not _CHANGELOG.match(f.name) or f.suffix.lower() not in (".md", ".rst", ".txt", ""): continue
        if f.stat().st_size > max_bytes: continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if len(text.split()) >= MIN_CHANGELOG_WORDS: out[f.name] = text
    return out


# ---- example files that the docs include from OUTSIDE the docs folder (FastAPI's docs_src/, Celery's examples/) ----
EXAMPLE_SUFFIXES = (".py", ".js", ".ts", ".go", ".rs", ".rb", ".java", ".toml", ".yaml", ".yml", ".json", ".sh", ".txt")
MAX_EXAMPLE_BYTES = 60_000
_INCLUDES = [re.compile(p) for p in (r"\{\*\s*(\S+?\.\w+)", r"\.\.\s+literalinclude::\s*(\S+)", r'--8<--\s*"([^"]+)"', r"\{\{<\s*(?:code|include)[^>]*?\"([^\"]+)\"")]
_VARIANT = re.compile(r"(_an)?(_py\d+)?$")


def included_dirs(pages: dict) -> dict:
    """{top-level repo folder: number of include directives pointing at it}, for includes that leave the docs folder.
    A path is read with its leading ../ removed; only its first folder counts, and a bare file name (CHANGES.rst) does not."""
    out: dict = {}
    for text in pages.values():
        for pat in _INCLUDES:
            for m in pat.finditer(text):
                p = re.sub(r"^(?:\.{1,2}/)+", "", m.group(1)).strip("/")
                if "/" in p and not p.startswith(("http", "docs/", "doc/")):
                    top = p.split("/")[0]
                    if re.fullmatch(r"[\w.-]+", top): out[top] = out.get(top, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def _variant_rank(name: str) -> tuple:
    stem = Path(name).stem
    m = re.search(r"(_an)?(?:_py(\d+))?$", stem)
    return (bool(m and m.group(1)), int(m.group(2) or 0) if m else 0)


def load_examples(root: str | Path, dirs: list[str]) -> dict:
    """{repo-relative path: text} of example files in `dirs`. Several versions of one example (tutorial001.py,
    tutorial001_py39.py, tutorial001_an_py310.py) are collapsed to one: the one with Annotated and the newest Python."""
    root = Path(root); best: dict = {}
    for d in dirs:
        base = root / d
        if not base.is_dir(): continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.suffix.lower() not in EXAMPLE_SUFFIXES or f.stat().st_size > MAX_EXAMPLE_BYTES or f.name.startswith("."): continue
            rel = f.relative_to(root).as_posix()
            key = (f.parent.as_posix(), _VARIANT.sub("", f.stem), f.suffix)
            if key not in best or _variant_rank(f.name) > _variant_rank(best[key].name): best[key] = f
    return {f.relative_to(root).as_posix(): f.read_text(encoding="utf-8", errors="replace") for f in sorted(best.values())}


def include_context(pages: dict, examples: dict, words_before: int = 60) -> dict:
    """{example file: text of the docs around the directives that include it}: the section heading and the words just before
    the directive. Used ONLY to index the file (so 'JWT login' finds tutorial004.py through the page that explains it);
    the model is shown the file itself, verbatim."""
    by_key = {}
    for path in examples:
        d, name = path.rsplit("/", 1); by_key.setdefault((d, _VARIANT.sub("", Path(name).stem), Path(name).suffix), path)
    ctx: dict = {}
    for text in pages.values():
        lines = text.split("\n"); head = ""; buf: list[str] = []
        for line in lines:
            hm = re.match(r"^\s{0,3}#{1,6}\s+(.*\S)", line)
            if hm: head = hm.group(1); buf = []; continue
            hit = next((m.group(1) for pat in _INCLUDES for m in [pat.search(line)] if m), None)
            if hit:
                p = re.sub(r"^(?:\.{1,2}/)+", "", hit).strip("/")
                dpart, _, name = p.rpartition("/")
                target = p if p in examples else by_key.get((dpart, _VARIANT.sub("", Path(name).stem), Path(name).suffix))
                if target: ctx.setdefault(target, []).append(head + " " + " ".join(buf)[-words_before * 7:])
                continue
            buf += line.split()
            buf = buf[-words_before:]
    return {k: " ".join(v) for k, v in ctx.items()}


# ---- what is in a registered docs folder besides documentation of the library's use (found after the second onboarding batch) ----
_CHANGELOG_PATH = re.compile(r"(?i)(^|/)(changelogs?|changes|history|release[-_ ]?notes?|releases?|news)([-_./]|$)")
_CONTRIBUTOR_PATH = re.compile(r"(?i)contribut|triage|release[-_ ]process|releasing|project[-_]layout|working[-_]with[-_]us|maintainer|governance|license[-_]compliance|testing|building|developer|command[-_]development|\bsource\b|install[-_]source")


def content_notes(pages: dict[str, str]) -> list[str]:
    """Plain-language warnings when much of a docs folder is not about USING the library. Advisory only."""
    notes = []; words = {k: len(t.split()) for k, t in pages.items()}; total = max(1, sum(words.values()))
    ch = sum(w for k, w in words.items() if _CHANGELOG_PATH.search(k))
    if ch / total >= 0.30:
        notes.append(f"{ch / total:.0%} of the words are changelog or release-note pages: they can crowd out the real documentation, and a version found there is a historical fact, not what the pinned version does")
    rest = [k for k in pages if not _CHANGELOG_PATH.search(k)]
    ct = [k for k in rest if _CONTRIBUTOR_PATH.search(k.rsplit("/", 1)[-1]) or "/contributing/" in k]
    if rest and len(ct) / len(rest) >= 0.40:
        notes.append(f"{len(ct)} of {len(rest)} pages ({len(ct) / len(rest):.0%}) look like contributor or maintainer documentation (e.g. {', '.join(sorted(k.rsplit('/', 1)[-1] for k in ct)[:3])}): the library's user documentation may live somewhere else, such as a website repository")
    return notes
