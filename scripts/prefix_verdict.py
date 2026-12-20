#!/usr/bin/env python3
"""Apply data/prefix_adoption_rule.json to the saved held-out benchmark reports and write reports/prefix_verdict.json."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def load(v, pt):
    d = json.load(open(ROOT / f"reports/retrieval_benchmark_{v}{pt}_heldout.json")); s = d["summary"]["held_out"]
    return {"macro6": s["macro_hit@6"], "low6": s["low_overlap_hit@6"], "n": s["questions"], "hits": round(s["micro_hit@6"] * s["questions"]),
            "ms": round(sum(l["ms_per_query"] for l in d["libraries"]) / len(d["libraries"]), 2)}
b, p, bp, pp = load("baseline", ""), load("prefix4", ""), load("baseline", "_perturbed"), load("prefix4", "_perturbed")
v = {"baseline_standard": b, "prefix4_standard": p, "baseline_perturbed": bp, "prefix4_perturbed": pp,
     "a_macro_not_below_baseline_by_0.005": p["macro6"] >= b["macro6"] - 0.005,
     "b_low_overlap_not_below_baseline": p["low6"] >= b["low6"],
     "c_perturbed_hits_higher_by_2": pp["hits"] - bp["hits"] >= 2,
     "d_query_time_at_most_3x": p["ms"] <= 3 * b["ms"]}
v["adopted"] = all(v[k] for k in v if k[:2] in ("a_", "b_", "c_", "d_"))
json.dump(v, open(ROOT / "reports/prefix_verdict.json", "w"), indent=1); print(json.dumps(v, indent=1))
