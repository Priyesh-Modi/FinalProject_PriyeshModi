#!/usr/bin/env python3
"""Run every code snippet from saved agent answers against its pinned library version."""
import glob, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.cli import code_check
from pinned_docs.runlog import log_run
lock = {l["name"]: l for l in json.load(open(ROOT / "data/libraries.lock.json"))["libraries"]}
out = []
for f in sorted(glob.glob(str(ROOT / "reports/eval/*/results.json"))):
    d = json.load(open(f)); lib = lock[d["meta"]["lib"]]
    for r in d["rows"]:
        code = ((r["agent"]["result"].get("answer") or {}).get("code"))
        if not code: continue
        cc = code_check(lib, code, ROOT)
        out.append({"run": Path(f).parent.name, "id": r["id"], "lib": lib["name"], "status": cc["status"],
                    "detail": cc["detail"], "stdout": cc["stdout"][:300], "code": code})
        print(f"{r['id']:5} {lib['name']:9} {cc['status']:17} {cc['detail'][:110]}", flush=True)
json.dump(out, open(ROOT / "reports/code_check_eval.json", "w"), indent=1)
from collections import Counter
print("snippets:", len(out), dict(Counter(o["status"] for o in out)))
log_run("scripts/code_check_eval.py", f"{len(out)} snippets: {dict(Counter(o['status'] for o in out))}; `reports/code_check_eval.json`")
