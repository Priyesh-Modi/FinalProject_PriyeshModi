#!/usr/bin/env python3
"""Count correct onboarding outcomes in the second batch from my labels (data/eval/onboarding_batch2_labels.json) and the saved results."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
lab = json.load(open(ROOT / "data/eval/onboarding_batch2_labels.json"))["scored"]; res = json.load(open(ROOT / "reports/onboarding_results_2.json"))
assert {r["spec"] for r in res} == set(lab), "labels and results cover different libraries"
out = {"n": len(res), "correct": sum(v == "correct" for v in lab.values()), "registered": sum(r["outcome"] == "registered" for r in res),
       "refused": sum(r["outcome"] == "refused" for r in res), "errors": sum(r["outcome"] == "error" for r in res),
       "predicted_registered_and_registered": sum(r["expect"] == "registered" and r["outcome"] == "registered" for r in res)}
json.dump(out, open(ROOT / "reports/onboarding_batch2_scores.json", "w"), indent=1); print(json.dumps(out, indent=1))
