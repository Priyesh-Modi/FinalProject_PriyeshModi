"""Load a docs snapshot (a directory of Markdown) and describe it in a manifest.

Every number in the manifest is computed here from the files on disk.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path


DOC_SUFFIXES = (".md", ".mdx", ".rst", ".adoc", ".asciidoc")  # .ipynb and docs generated from code are NOT read


class SnapshotError(Exception):
    pass


def _git(root: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                             text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def load_snapshot(root: str | Path, docs_subdir: str = "docs", suffixes: tuple = DOC_SUFFIXES) -> dict:
    """Return {path -> text} for every .md under root/docs_subdir (paths relative to root)."""
    root = Path(root)
    docs = root / docs_subdir
    if not docs.is_dir():
        raise SnapshotError(f"no '{docs_subdir}/' directory under {root}")
    pages = {}
    for p in sorted(q for q in docs.rglob("*") if q.is_file() and q.suffix in suffixes):
        pages[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8", errors="replace")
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
