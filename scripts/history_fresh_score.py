#!/usr/bin/env python3
"""Apply data/history_adoption_rule_fresh.json to the saved run; the 'wrong' count is a human-style reading kept in data/eval/history_eval_fresh_labels.json."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
d = json.load(open(ROOT / "reports/history_eval_fresh_results.json")); rows = [r for v in d.values() for r in v]
ans = [r for r in rows if r["item"]["kind"] == "answerable"]; traps = [r for r in rows if r["item"]["kind"] == "trap"]
lab = json.load(open(ROOT / "data/eval/history_eval_fresh_labels.json"))
res = {"n_answerable": len(ans), "on_answered": sum(r["on"]["status"] == "QUOTES_FOUND" for r in ans), "off_answered": sum(r["off"]["status"] == "QUOTES_FOUND" for r in ans),
       "traps_answered": sum(r["on"]["status"] == "QUOTES_FOUND" for r in traps), "n_traps": len(traps), "on_answers_wrong_by_reading": lab["wrong_on_answers"]}
res["a_pass"] = res["on_answered"] >= 8 and res["on_answered"] >= 2 * res["off_answered"]
res["b_pass"] = res["traps_answered"] == 0
res["c_pass"] = res["on_answers_wrong_by_reading"] == 0
res["adopted"] = res["a_pass"] and res["b_pass"] and res["c_pass"]
json.dump(res, open(ROOT / "reports/history_eval_fresh_scores.json", "w"), indent=1); print(json.dumps(res, indent=1))
