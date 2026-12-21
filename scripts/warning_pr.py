#!/usr/bin/env python3
"""Precision and recall of the tool's advisory WARNING as a detector of claims that are not fully backed by their quote,
using the author's blind ratings (data/eval/blind_check_responses*.txt) as ground truth.
Definitions fixed before looking at any number: unit = a claim in the 16 real (non-control) blind-check answers;
positive (truth) = the author rated it P or N; predicted positive = the saved run of that answer put at least one warning on that claim."""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
key = json.load(open(ROOT / "data/eval/blind_check_key.json"))["items"]
sr = json.load(open(ROOT / "reports/spot_check/results.json")); rr = json.load(open(ROOT / "reports/retry_eval_results.json"))
def warnings(item):
    if item["origin"] == "spot_check":
        rec = next(r["result"] for rows in sr.values() for r in rows if r["item"]["id"] == item["id"])
    else:
        rec = next(r["second"] for rows in rr.values() for r in rows if r["item"]["id"] == item["id"])
    return [bool(c.get("warnings")) for c in rec["attempts"][-1]["check"]["claims"]]
def ratings(path):
    out = {}
    for line in open(path):
        m = re.match(r"^(A\d\d)\.(\d+)\s+([YPN])\s*$", line.strip())
        if m: out[(m.group(1), int(m.group(2)))] = m.group(3)
    return out
res = {}
for tag, f in (("first_submission", "blind_check_responses.txt"), ("corrected", "blind_check_responses_corrected.txt")):
    R = ratings(ROOT / "data/eval" / f); tp = fp = fn = tn = 0
    for it in key:
        if it["mine"] == "CONTROL": continue
        w = warnings(it)
        for k in range(1, it["n_claims"] + 1):
            truth = R[(it["code"], k)] in "PN"; pred = w[k - 1]
            tp += truth and pred; fp += (not truth) and pred; fn += truth and (not pred); tn += (not truth) and (not pred)
    res[tag] = {"claims": tp + fp + fn + tn, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": f"{tp}/{tp + fp}", "recall": f"{tp}/{tp + fn}", "specificity": f"{tn}/{tn + fp}"}
json.dump(res, open(ROOT / "reports/warning_pr.json", "w"), indent=1); print(json.dumps(res, indent=1))
