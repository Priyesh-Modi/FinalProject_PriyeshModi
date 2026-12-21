#!/usr/bin/env python3
"""A blind check of claim support by the HUMAN author.
  build : draw 16 answers I labelled earlier (seeded) + 4 controls (a claim's quote swapped for a quote from another answer, wrong by construction);
          write docs/blind_check/SHEET.md (what the human reads), data/eval/blind_check_responses.txt (what the human fills in) and
          data/eval/blind_check_key.json (my labels and the controls: the human should NOT open this before rating)
  score : compare the human's ratings with my labels; write reports/blind_check.json and docs/blind_check/RESULT.md
Plan: data/blind_check_plan.json (committed before the human rates)."""
import argparse, json, random, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SHEET, RESP, KEY = ROOT / "docs/blind_check/SHEET.md", ROOT / "data/eval/blind_check_responses.txt", ROOT / "data/eval/blind_check_key.json"
MAX_CLAIMS = 5


def pool():
    out = []
    sl = json.load(open(ROOT / "data/eval/spotcheck_labels.json"))["labels"]; sr = json.load(open(ROOT / "reports/spot_check/results.json"))
    for lib, rows in sr.items():
        for r in rows:
            i = r["item"]["id"]
            if i in sl and sl[i]["label"] in ("SUPPORTED", "WEAK") and r["result"]["status"] == "QUOTES_FOUND":
                out.append({"id": i, "lib": lib, "question": r["item"]["question"], "answer": r["result"]["answer"], "mine": sl[i]["label"], "note": sl[i]["note"], "origin": "spot_check"})
    rl = json.load(open(ROOT / "data/eval/retry_eval_labels.json"))["second_pass_answers"]; rr = json.load(open(ROOT / "reports/retry_eval_results.json"))
    for lib, rows in rr.items():
        for r in rows:
            i = r["item"]["id"]
            if i in rl and r.get("second") and r["second"]["status"] == "QUOTES_FOUND":
                out.append({"id": i, "lib": lib, "question": r["item"]["question"], "answer": r["second"]["answer"], "mine": rl[i]["label"], "note": rl[i]["note"], "origin": "retry_eval"})
    return [p for p in out if 1 <= len(p["answer"].get("claims", [])) <= MAX_CLAIMS]


def build():
    P = sorted(pool(), key=lambda p: p["id"]); rng = random.Random("blind-check-2026-12-20"); rng.shuffle(P)
    real, rest = P[:16], P[16:]
    controls = []
    for c in rest[:4]:
        other = rng.choice([p for p in P if p["id"] != c["id"]]); oq = rng.choice(other["answer"]["claims"])
        cl = json.loads(json.dumps(c["answer"]["claims"])); j = rng.randrange(len(cl)); orig = cl[j]["quote"]
        cl[j]["quote"], cl[j]["source"] = oq["quote"], oq["source"]
        controls.append({**c, "answer": {**c["answer"], "claims": cl}, "mine": "CONTROL", "note": f"claim {j+1}'s quote was replaced by a quote from {other['id']}; original quote: {orig[:120]}", "swapped_claim": j + 1})
    items = real + controls; rng.shuffle(items)
    for n, it in enumerate(items, 1): it["code"] = f"A{n:02d}"
    sheet = ["# Blind check: does each quote support its claim?\n",
             "You are checking what a citing tool prints. For every claim below the tool showed the quote underneath it. **Rate each claim by reading only its quote.** Do not look the answer up in the docs and do not open `data/eval/blind_check_key.json` until you have rated everything.\n",
             "- **Y** = everything the claim says is in the quote (it may rephrase; it may not add anything)\n- **P** = the quote supports the gist, but the claim adds a name, number, reason or detail that the quote does not contain\n- **N** = the quote does not support the claim (off topic, or says something else)\n",
             "Put your rating next to each claim id in `data/eval/blind_check_responses.txt` (replace the `?`). Use `-` to skip one you cannot judge. 45 claims in 20 answers; allow 25 to 40 minutes. Some answers may be deliberately broken.\n"]
    resp = ["# Replace each ? with Y, P or N. Lines starting with # are ignored. Rate by reading the quote only.\n"]
    for it in items:
        sheet.append(f"\n## {it['code']}  ({it['lib']})\n**Question:** {it['question']}\n")
        for k, c in enumerate(it["answer"]["claims"], 1):
            sheet.append(f"**{it['code']}.{k} Claim:** {c['text']}\n> {c['quote']}\n*(source: {c['source']})*\n")
            resp.append(f"{it['code']}.{k} ?")
    SHEET.write_text("\n".join(sheet)); RESP.write_text("\n".join(resp) + "\n")
    json.dump({"seed": "blind-check-2026-12-20", "items": [{k: it[k] for k in ("code", "id", "lib", "mine", "note", "origin") if k in it} | ({"swapped_claim": it["swapped_claim"]} if "swapped_claim" in it else {}) | {"n_claims": len(it["answer"]["claims"])} for it in items]}, open(KEY, "w"), indent=1)
    print(len(items), "items,", sum(len(i["answer"]["claims"]) for i in items), "claims;", len(real), "real +", len(controls), "controls")


def derive(ratings):
    r = [x for x in ratings if x in "YPN"]
    if not r: return None
    return "SUPPORTED" if all(x == "Y" for x in r) else ("UNSUPPORTED" if "N" in r else "WEAK")


def score(resp=None, tag=""):
    key = json.load(open(KEY))["items"]; rat = {}
    for line in open(resp or RESP):
        m = re.match(r"^(A\d\d)\.(\d+)\s+([YPNypn?-])\s*$", line.strip())
        if m: rat[(m.group(1), int(m.group(2)))] = m.group(3).upper()
    if not rat or all(v == "?" for v in rat.values()): print("no ratings yet"); sys.exit(1)
    rows = []; claim_counts = {"Y": 0, "P": 0, "N": 0}
    for it in key:
        rs = [rat.get((it["code"], k), "?") for k in range(1, it["n_claims"] + 1)]
        for x in rs:
            if x in claim_counts: claim_counts[x] += 1
        rows.append({**it, "ratings": rs, "human": derive(rs)})
    answered = [r for r in rows if r["human"]]; real = [r for r in answered if r["mine"] != "CONTROL"]; ctl = [r for r in answered if r["mine"] == "CONTROL"]
    bi = lambda s: s == "SUPPORTED"       # fully supported vs anything less
    a = sum(bi(r["human"]) == bi(r["mine"]) for r in real)
    pm = sum(bi(r["mine"]) for r in real) / max(1, len(real)); ph = sum(bi(r["human"]) for r in real) / max(1, len(real)); po = a / max(1, len(real))
    pe = pm * ph + (1 - pm) * (1 - ph); kappa = round((po - pe) / (1 - pe), 3) if pe < 1 else None
    out = {"rated_real": len(real), "rated_controls": len(ctl), "agreement_fully_supported_vs_not": f"{a}/{len(real)}", "cohens_kappa": kappa,
           "controls_caught_as_not_fully_supported": f"{sum(not bi(r['human']) for r in ctl)}/{len(ctl)}",
           "controls_caught_as_N_on_the_swapped_claim": f"{sum(rat.get((r['code'], r['swapped_claim'])) == 'N' for r in ctl)}/{len(ctl)}",
           "claim_ratings": claim_counts,
           "human_fully_supported": f"{sum(bi(r['human']) for r in real)}/{len(real)}", "mine_fully_supported": f"{sum(bi(r['mine']) for r in real)}/{len(real)}",
           "disagreements": [{"code": r["code"], "id": r["id"], "mine": r["mine"], "human": r["human"], "ratings": r["ratings"], "my_note": r["note"]} for r in real if bi(r["human"]) != bi(r["mine"])]}
    json.dump(out, open(ROOT / f"reports/blind_check{tag}.json", "w"), indent=1); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "score"]); ap.add_argument("--responses", help="score another response file (the corrected ratings)"); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    build() if a.mode == "build" else score(Path(a.responses) if a.responses else None, a.tag)
