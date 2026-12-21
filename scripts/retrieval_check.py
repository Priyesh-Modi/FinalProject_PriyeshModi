#!/usr/bin/env python3
"""Model-free retrieval metric: does the chunk holding the gold quote reach the top K?
usage: retrieval_check.py EVAL.jsonl SNAPSHOT_DIR [--docs-subdir docs] [--k 6] [--boost 0|default]
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pinned_docs.quotes import normalize
from pinned_docs.retrieval import BM25, chunk_pages
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot

ap = argparse.ArgumentParser(); ap.add_argument("eval"); ap.add_argument("snapshot")
ap.add_argument("--docs-subdir", default="docs"); ap.add_argument("--k", type=int, default=6)
ap.add_argument("--boost", type=float, default=None); a = ap.parse_args()
pages = load_snapshot(a.snapshot, a.docs_subdir)
kw = {} if a.boost is None else {"identifier_boost": a.boost}
idx = BM25(chunk_pages(pages), **kw)
items = [json.loads(l) for l in open(a.eval) if l.strip() and '"answerable"' in l]
hit = 0; rows = []
for it in items:
    g = normalize(it["gold_quote"])
    gold = {(c.source, c.index) for c in idx.chunks if c.source == it["gold_source"] and g in normalize(c.text)}
    ranked = [(c.source, c.index) for _, c in idx.search(it["question"], len(idx.chunks))]
    rank = min((ranked.index(x) + 1 for x in gold if x in ranked), default=None)
    ok = rank is not None and rank <= a.k; hit += ok
    rows.append((it["id"], rank, ok, len(gold)))
for r in rows:
    if not r[2]: print(f"  MISS {r[0]}: gold chunk rank={r[1]} (gold chunks found: {r[3]})")
print(f"gold chunk in top {a.k}: {hit}/{len(items)}  boost={a.boost if a.boost is not None else 'default'}")
log_run("scripts/retrieval_check.py " + " ".join(sys.argv[1:]), f"gold chunk in top {a.k}: {hit}/{len(items)}")
