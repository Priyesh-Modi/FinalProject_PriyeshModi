#!/usr/bin/env python3
"""Run the mutation check on every library in data/libraries.lock.json; write reports/all_libraries.{json,md}."""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.runlog import log_run
SEEDS = (7, 99)
lock = json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]
rows = []
for lib in lock:
    if lib["status"] == "error": rows.append({"name": lib["name"], "status": "fetch_error"}); continue
    row = {"name": lib["name"], "tag": lib["tag"], "pages": lib["manifest"]["pages"],
           "words": lib["manifest"]["words"], "fetch_status": lib["status"], "seeds": {}}
    for seed in SEEDS:
        out = ROOT / f"reports/mutation/{lib['name']}-seed{seed}.json"
        r = subprocess.run([sys.executable, str(ROOT / "scripts/mutation_check.py"), str(ROOT / "data/snapshots" / lib["name"]),
                            "--n", "300", "--seed", str(seed), "--out", str(out), "--docs-subdir", lib["docs"],
                            "--suffixes", ",".join(lib.get("suffixes", [".md", ".mdx", ".rst"]))], capture_output=True, text=True)
        if not out.exists(): row["seeds"][seed] = {"error": (r.stderr or r.stdout)[-200:]}; continue
        j = json.load(open(out))
        row["seeds"][seed] = {"controls": j["controls"], "controls_passed": j["controls_passed"],
                              "valid_mutants": j["total_valid_mutants"], "caught": j["total_caught"]}
    rows.append(row); print(row["name"], row["seeds"], flush=True)
(ROOT / "reports/all_libraries.json").write_text(json.dumps(rows, indent=2))
md = ["| Library | Tag | Pages | Words | Controls passed (seed 7 / 99) | Mutants caught (seed 7 / 99) |", "|---|---|---|---|---|---|"]
for r in rows:
    if "seeds" not in r: md.append(f"| {r['name']} | fetch error | | | | |"); continue
    c = [r["seeds"].get(s, {}) for s in SEEDS]
    f = lambda k, d=None: " / ".join(f"{x[k]}" if k in x else "ERR" for x in c)
    md.append(f"| {r['name']} | {r['tag']} | {r['pages']} | {r['words']} | "
              + " / ".join(f"{x.get('controls_passed','ERR')}/{x.get('controls','?')}" for x in c) + " | "
              + " / ".join(f"{x.get('caught','ERR')}/{x.get('valid_mutants','?')}" for x in c) + " |")
(ROOT / "reports/all_libraries.md").write_text("\n".join(md) + "\n")
log_run("scripts/run_all.py", f"{len(rows)} libraries x {len(SEEDS)} seeds; `reports/all_libraries.md`")
