#!/usr/bin/env python3
"""Audit an eval set against its snapshot BEFORE anything is scored.
  answerable: gold_quote must be a verbatim substring of gold_source (so the key is real)
  trap:       absent_term must appear nowhere in the snapshot (so refusing is the right answer)
Exits non-zero on any violation.
usage: validate_evalset.py EVAL.jsonl SNAPSHOT_DIR [--docs-subdir docs] [--changelog]
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pinned_docs.quotes import normalize
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_changelogs, load_snapshot

ev, snap = sys.argv[1], sys.argv[2]
sub = sys.argv[sys.argv.index("--docs-subdir") + 1] if "--docs-subdir" in sys.argv else "docs"
pages = load_snapshot(snap, sub)
if "--changelog" in sys.argv: pages = {**pages, **load_changelogs(snap)}     # keys and traps are checked against docs AND the root-level changelog
norm = {p: normalize(t) for p, t in pages.items()}
items = [json.loads(l) for l in open(ev) if l.strip()]
bad = []
for it in items:
    if it["kind"] == "answerable":
        if normalize(it["gold_quote"]) not in norm.get(it["gold_source"], ""):
            bad.append((it["id"], "gold quote not verbatim in gold source"))
    else:
        hits = [p for p, t in norm.items() if it["absent_term"].lower() in t.lower()]
        if hits: bad.append((it["id"], f"trap term {it['absent_term']!r} IS in the docs: {hits[:3]}"))
ids = [i["id"] for i in items]
if len(set(ids)) != len(ids): bad.append(("-", "duplicate ids"))
print(f"{len(items)} items: {sum(i['kind']=='answerable' for i in items)} answerable, "
      f"{sum(i['kind']=='trap' for i in items)} trap; violations: {len(bad)}")
for b in bad: print("  VIOLATION", *b)
log_run("scripts/validate_evalset.py " + " ".join(sys.argv[1:]), f"{len(items)} items; {len(bad)} violations")
sys.exit(1 if bad else 0)
