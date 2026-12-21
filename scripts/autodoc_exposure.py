#!/usr/bin/env python3
"""What share of each registered library's pages use autodoc/mkdocstrings directives (content pulled from source docstrings, so
NOT in the text the tool reads)? Writes reports/autodoc_exposure.{json,md}."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import autodoc_share, load_snapshot
rows = []
for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]:
    if "@" in l["name"] or l.get("status") != "ok" or not (ROOT / "data/snapshots" / l["name"]).exists(): continue
    pages = load_snapshot(ROOT / "data/snapshots" / l["name"], l["docs"], tuple(l.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"])))
    rows.append({"lib": l["name"], **autodoc_share(pages)})
rows.sort(key=lambda r: -r["share"])
json.dump(rows, open(ROOT / "reports/autodoc_exposure.json", "w"), indent=1)
md = ["| Library | Pages with autodoc directives | Pages | Share |", "|---|---|---|---|"] + [f"| {r['lib']} | {r['pages_with_autodoc']} | {r['pages']} | {r['share']:.0%} |" for r in rows]
(ROOT / "reports/autodoc_exposure.md").write_text("\n".join(md) + "\n")
hi = [r for r in rows if r["share"] >= 0.10]
print("\n".join(md[:16])); print(f"... {len(hi)} of {len(rows)} libraries have autodoc directives on 10%+ of their pages")
log_run("scripts/autodoc_exposure.py", f"{len(rows)} libraries; {len(hi)} with autodoc on 10%+ of pages; `reports/autodoc_exposure.md`")
