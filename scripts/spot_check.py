#!/usr/bin/env python3
"""End-to-end spot check on libraries the pipeline was not tuned on.
  select : seeded draw of N model-written benchmark questions per library + the hand-written traps -> data/eval/spotcheck.jsonl
  run    : run the real agent (claude -p) on each; write reports/spot_check/results.json and one reading sheet per library
Labels (my reading of each answer) go in data/eval/spotcheck_labels.json and are summarised by the claims ledger."""
import argparse, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.agent import Agent
from pinned_docs.models import ClaudeCLI
from pinned_docs.retrieval import BM25, chunk_pages
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot
LIBS = ["django", "fastify", "mdbook", "tornado"]
SPOT = ROOT / "data/eval/spotcheck.jsonl"


def select(n):
    rows = []
    for lib in LIBS:
        qs = [json.loads(l) for l in open(ROOT / f"data/eval/auto/{lib}.jsonl")]
        random.Random(f"spot-{lib}").shuffle(qs)
        rows += [{**q, "kind": "answerable"} for q in qs[:n]]
    rows += [json.loads(l) for l in open(ROOT / "data/eval/spotcheck_traps.jsonl")]
    SPOT.write_text("".join(json.dumps(r) + "\n" for r in rows)); print(len(rows), "items ->", SPOT)


def run_lib(lib, items, lock):
    L = lock[lib]
    pages = load_snapshot(ROOT / "data/snapshots" / lib, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst"])))
    ag = Agent(lib, L["tag"], pages, ClaudeCLI())
    out = []
    for it in items:
        res = ag.ask(it["question"])
        rank = None
        if it["kind"] == "answerable":
            from pinned_docs.quotes import normalize
            g = normalize(it["gold_quote"])
            gold = {(c.source, c.index) for c in ag.index.chunks if c.source == it["gold_source"] and g in normalize(c.text)}
            ranked = [(c.source, c.index) for _, c in ag.index.search(it["question"], len(ag.index.chunks))]
            rank = next((i + 1 for i, k in enumerate(ranked) if k in gold), None)
        out.append({"item": it, "result": res, "gold_rank": rank}); print(lib, it["id"], res["status"], flush=True)
    return lib, out


def sheet(lib, rows):
    md = [f"# Spot check: {lib}\n"]
    for r in rows:
        it, res = r["item"], r["result"]; ans = res.get("answer") or {}
        md.append(f"## {it['id']} ({it['kind']})\n**Q:** {it['question']}\n")
        if it["kind"] == "answerable": md.append(f"**Key sentence (from the docs):** {it['gold_quote']}\n\n**Key chunk rank in retrieval:** {r['gold_rank']}\n")
        else: md.append(f"**Trap ({it['trap_type']}):** the docs never mention `{it['absent_term']}`; refusing is correct.\n")
        md.append(f"**Agent status:** {res['status']} ({len(res['attempts'])} attempt(s))\n")
        if ans.get("refusal"): md.append(f"**Refusal:** {ans['refusal']}\n")
        chk = res["attempts"][-1].get("check", {}).get("claims", []) if res["attempts"] else []
        for c, k in zip(ans.get("claims", []), chk):
            md.append(f"- **Claim:** {c['text']}\n  - quote ({c['source']}): {c['quote']}\n" + "".join(f"  - WARNING: {w}\n" for w in k.get("warnings", [])))
        md.append("")
    (ROOT / f"reports/spot_check/{lib}.md").write_text("\n".join(md))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "run"]); ap.add_argument("--n", type=int, default=8); a = ap.parse_args()
    if a.mode == "select": select(a.n); sys.exit()
    (ROOT / "reports/spot_check").mkdir(parents=True, exist_ok=True)
    items = [json.loads(l) for l in open(SPOT)]
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    by = {lib: [i for i in items if i["lib"] == lib] for lib in LIBS}
    with ThreadPoolExecutor(4) as ex: done = list(ex.map(lambda lib: run_lib(lib, by[lib], lock), LIBS))
    allr = {lib: rows for lib, rows in done}
    for lib, rows in allr.items(): sheet(lib, rows)
    json.dump(allr, open(ROOT / "reports/spot_check/results.json", "w"), indent=1)
    from collections import Counter
    c = Counter(r["result"]["status"] for rows in allr.values() for r in rows)
    log_run("scripts/spot_check.py run", f"{sum(c.values())} questions on {len(LIBS)} libraries; statuses {dict(c)}; `reports/spot_check/`")
