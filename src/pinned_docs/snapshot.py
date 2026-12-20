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
