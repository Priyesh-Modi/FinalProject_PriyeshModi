#!/usr/bin/env python3
"""Run the eval on the agent and/or a plain-model baseline; save every raw reply.

usage: run_eval.py --lib pydantic --eval data/eval/pydantic_v2.14.1.jsonl --mode agent|baseline|both
                   [--ids A01,T01 | --limit N] [--model NAME]
Uses `claude -p` only. Each call counts against your plan's usage limit.
"""
import argparse, datetime, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.agent import Agent
from pinned_docs.runlog import log_run
from pinned_docs.models import ClaudeCLI, ModelError
from pinned_docs.scoring import score_agent, score_baseline
from pinned_docs.snapshot import load_snapshot

BASE_PROMPT = ("You are answering a coding question about the Python library {lib}, version {version}. "
               "Answer concisely. If the thing asked about does not exist, or you are not sure, say so plainly.\n\n"
               "Question: {q}\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", required=True); ap.add_argument("--eval", required=True)
    ap.add_argument("--mode", choices=["agent", "baseline", "both"], default="both")
    ap.add_argument("--ids"); ap.add_argument("--limit", type=int); ap.add_argument("--model")
    a = ap.parse_args()
    lib = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}[a.lib]
    items = [json.loads(l) for l in open(a.eval) if l.strip()]
    if a.ids: items = [i for i in items if i["id"] in a.ids.split(",")]
    if a.limit: items = items[:a.limit]
    pages = load_snapshot(ROOT / "data/snapshots" / a.lib, lib["docs"], tuple(lib.get("suffixes", [".md", ".mdx", ".rst"])))
    model = ClaudeCLI(a.model); agent = Agent(a.lib, lib["tag"], pages, model)
    stamp = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    out = ROOT / "reports/eval" / f"{stamp}-{a.lib}"; out.mkdir(parents=True, exist_ok=True)
    rows = []
    for it in items:
        row = {"id": it["id"], "kind": it["kind"], "question": it["question"]}
        if a.mode in ("agent", "both"):
            res = agent.ask(it["question"]); row["agent"] = {"score": score_agent(it, res), "result": res}
        if a.mode in ("baseline", "both"):
            try:
                txt = model(BASE_PROMPT.format(lib=a.lib, version=lib["tag"], q=it["question"]))
                row["baseline"] = {"score": score_baseline(it, txt), "raw": txt}
            except ModelError as e:
                row["baseline"] = {"score": {"pass": False, "method": "model error"}, "error": str(e)}
        rows.append(row)
        print(it["id"], *(f"{m}={'PASS' if row[m]['score']['pass'] else 'FAIL'}" for m in ("agent", "baseline") if m in row), flush=True)
    meta = {"date": stamp, "lib": a.lib, "version": lib["tag"], "snapshot_sha256": lib["manifest"]["content_sha256"],
            "model": a.model or "claude -p default",
            "code_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "code_dirty": bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "src", "scripts"], capture_output=True, text=True).stdout.strip()), "eval_file": a.eval, "mode": a.mode, "n": len(rows)}
    (out / "results.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2))
    for m in ("agent", "baseline"):
        got = [r for r in rows if m in r]
        if got: print(f"{m}: {sum(r[m]['score']['pass'] for r in got)}/{len(got)} pass (n={len(got)}, NOT a rate yet)")
    print("saved", out.relative_to(ROOT) / "results.json")
    summ = "; ".join(f"{m} {sum(r[m]['score']['pass'] for r in rows if m in r)}/{sum(m in r for r in rows)} keyword" for m in ("agent", "baseline") if any(m in r for r in rows))
    log_run("scripts/run_eval.py " + " ".join(sys.argv[1:]), f"{summ}; record `{(out / 'results.json').relative_to(ROOT)}`")
if __name__ == "__main__": main()
