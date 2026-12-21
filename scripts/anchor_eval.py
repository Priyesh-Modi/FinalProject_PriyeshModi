#!/usr/bin/env python3
"""Run the anchor check over every QUOTES_FOUND (formerly VERIFIED) answer in saved eval runs and list the flags."""
import glob, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.anchors import anchors, unanchored
from pinned_docs.runlog import log_run
rows = []
for f in sorted(glob.glob(str(ROOT / "reports/eval/*/results.json"))):
    _d = json.load(open(f))
    for r in _d["rows"]:
        a = r["agent"]["result"]
        if a["status"] not in ("QUOTES_FOUND", "VERIFIED"): continue
        for i, c in enumerate(a["answer"]["claims"]):
            rows.append({"lib": _d["meta"]["lib"], "id": r["id"], "n": i + 1, "text": c["text"], "quote": c["quote"],
                         "anchors": anchors(c["text"]), "missing": unanchored(c["text"], c["quote"])})
flag = [r for r in rows if r["missing"]]
print(f"claims={len(rows)} with_anchors={sum(bool(r['anchors']) for r in rows)} flagged={len(flag)}")
for r in flag:
    print(f"\n[{r['id']} c{r['n']}] missing={r['missing']}\n  claim: {r['text'][:200]}\n  quote: {r['quote'][:160]!r}")
json.dump(rows, open(ROOT / "reports/anchor_eval.json", "w"), indent=1)
log_run("scripts/anchor_eval.py", f"{len(rows)} claims, {len(flag)} flagged; `reports/anchor_eval.json`")
