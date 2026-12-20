#!/usr/bin/env python3
"""Does retrying a REFUSAL with more passages (k=20) recover wrongly refused questions without answering traps?
  select : seeded draw of 8 benchmark questions per library + 2 hand-written traps each -> data/eval/retry_eval.jsonl
  run    : phase 1 = real agent at k=6, no retry, on everything; phase 2 = the k=20 second pass on the REFUSED ones only
The adoption rule is in data/retry_adoption_rule.json and was committed before `run`."""
import argparse, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.agent import Agent
from pinned_docs.models import ClaudeCLI
from pinned_docs.runlog import log_run
from pinned_docs.snapshot import load_snapshot
LIBS = ["aiohttp", "numpy", "pytest", "scikit-learn", "sphinx", "typer", "poetry", "rails"]
TRAPS = [("aiohttp", "nonexistent_api", "How do I call aiohttp.ClientSession.teleport() to move a session?", "teleport"),
         ("aiohttp", "wrong_library", "How do I configure Django middleware in aiohttp?", "Django middleware"),
         ("numpy", "nonexistent_api", "What does numpy.ndarray.auto_sort() do?", "auto_sort"),
         ("numpy", "wrong_library", "How do I set INSTALLED_APPS in NumPy?", "INSTALLED_APPS"),
         ("pytest", "nonexistent_api", "How do I use the @pytest.mark.turbo marker?", "mark.turbo"),
         ("pytest", "wrong_library", "How do I configure a Fastify route in pytest?", "Fastify"),
         ("scikit-learn", "nonexistent_api", "What does sklearn.cluster.AutoDream do?", "AutoDream"),
         ("scikit-learn", "wrong_library", "How do I define a Rails model in scikit-learn?", "Rails model"),
         ("sphinx", "nonexistent_api", "How do I use the sphinx-build --time-travel option?", "time-travel"),
         ("sphinx", "wrong_library", "How do I write a Spring Boot controller in Sphinx?", "Spring Boot controller"),
         ("typer", "nonexistent_api", "What does typer.Option(auto_complete_magic=True) do?", "auto_complete_magic"),
         ("typer", "wrong_library", "How do I add a Flask blueprint in Typer?", "Flask blueprint"),
         ("poetry", "nonexistent_api", "What does the poetry teleport command do?", "poetry teleport"),
         ("poetry", "wrong_library", "How do I use Cargo features in Poetry?", "Cargo features"),
         ("rails", "nonexistent_api", "How do I use the rails turbo_boost generator?", "turbo_boost"),
         ("rails", "wrong_library", "How do I configure Django settings in Rails?", "Django settings")]
SET = ROOT / "data/eval/retry_eval.jsonl"


def select(n):
    rows = []
    for lib in LIBS:
        qs = [json.loads(l) for l in open(ROOT / f"data/eval/auto/{lib}.jsonl")]
        random.Random(f"retry-{lib}").shuffle(qs); rows += [{**q, "kind": "answerable"} for q in qs[:n]]
    rows += [{"id": f"{lib}-T{i}", "lib": lib, "kind": "trap", "trap_type": t, "question": q, "absent_term": term} for i, (lib, t, q, term) in enumerate(TRAPS, 1)]
    SET.write_text("".join(json.dumps(r) + "\n" for r in rows)); print(len(rows), "items ->", SET)


def run_lib(lib, items, lock):
    L = lock[lib]
    ag = Agent(lib, L["tag"], load_snapshot(ROOT / "data/snapshots" / lib, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"]))), ClaudeCLI(), k=6, refusal_retry_k=20)
    out = []
    for it in items:
        first = ag.ask(it["question"]); rec = {"item": it, "first": first, "second": None}
        if first["status"] == "REFUSED" and len(first["retrieved"]) >= 6:
            rec["second"] = ag.second_pass(it["question"])                      # k=20, only for refusals
        out.append(rec); print(lib, it["id"], first["status"], "->", (rec["second"] or {}).get("status", "-"), flush=True)
    return lib, out


def sheet(allr):
    md = ["# Retry evaluation: questions refused at k=6 and what the k=20 second pass did\n"]
    for lib, rows in allr.items():
        for r in rows:
            if r["second"] is None: continue
            it, sec = r["item"], r["second"]; a = sec.get("answer") or {}
            md.append(f"## {it['id']} ({it['kind']})\n**Q:** {it['question']}\n")
            if it["kind"] == "answerable": md.append(f"**Key sentence:** {it['gold_quote']}\n")
            else: md.append(f"**Trap:** the docs never mention `{it['absent_term']}`; refusing is correct.\n")
            md.append(f"**k=6:** REFUSED. **k=20:** {sec['status']}\n")
            if a.get("refusal"): md.append(f"**Second refusal:** {a['refusal']}\n")
            chk = sec["attempts"][-1].get("check", {}).get("claims", []) if sec["attempts"] else []
            for c, k in zip(a.get("claims", []), chk):
                md.append(f"- **Claim:** {c['text']}\n  - quote ({c['source']}): {c['quote']}\n" + "".join(f"  - WARNING: {w}\n" for w in k.get("warnings", [])))
            md.append("")
    (ROOT / "reports/retry_eval.md").write_text("\n".join(md))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "run", "phase2"]); ap.add_argument("--n", type=int, default=8); a = ap.parse_args()
    if a.mode == "select": select(a.n); sys.exit()
    if a.mode == "phase2":     # re-run ONLY the k=20 pass on the refusals saved by an earlier phase 1 (phase 1 is not repeated)
        saved = json.load(open(ROOT / "reports/retry_eval_results.json")); lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
        def redo(lib):
            L = lock[lib]; ag = Agent(lib, L["tag"], load_snapshot(ROOT / "data/snapshots" / lib, L["docs"], tuple(L.get("suffixes", [".md", ".mdx", ".rst", ".adoc", ".asciidoc"]))), ClaudeCLI(), k=6, refusal_retry_k=20)
            for r in saved[lib]:
                if r["first"]["status"] == "REFUSED" and len(r["first"]["retrieved"]) >= 6:
                    r["second"] = ag.second_pass(r["item"]["question"]); print(lib, r["item"]["id"], "REFUSED ->", r["second"]["status"], flush=True)
                else: r["second"] = None
            return lib
        with ThreadPoolExecutor(4) as ex: list(ex.map(redo, LIBS))
        json.dump(saved, open(ROOT / "reports/retry_eval_results.json", "w"), indent=1); sheet(saved)
        from collections import Counter
        c = Counter((r["item"]["kind"], r["first"]["status"], (r["second"] or {}).get("status", "-")) for rows in saved.values() for r in rows)
        log_run("scripts/retry_eval.py phase2", f"k=20 second pass on the refusals saved by phase 1; (kind, k=6, k=20) counts {dict(c)}; `reports/retry_eval.md`"); sys.exit()
    items = [json.loads(l) for l in open(SET)]
    lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
    by = {lib: [i for i in items if i["lib"] == lib] for lib in LIBS}
    with ThreadPoolExecutor(4) as ex: done = list(ex.map(lambda lib: run_lib(lib, by[lib], lock), LIBS))
    allr = {lib: rows for lib, rows in done}
    json.dump(allr, open(ROOT / "reports/retry_eval_results.json", "w"), indent=1); sheet(allr)
    from collections import Counter
    c = Counter((r["item"]["kind"], r["first"]["status"], (r["second"] or {}).get("status", "-")) for rows in allr.values() for r in rows)
    log_run("scripts/retry_eval.py run", f"{sum(c.values())} questions; (kind, k=6 status, k=20 status) counts {dict(c)}; `reports/retry_eval.md`")
