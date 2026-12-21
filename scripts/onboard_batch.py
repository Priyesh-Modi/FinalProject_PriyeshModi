#!/usr/bin/env python3
"""Run `pinned-docs add` on every candidate in data/onboarding_candidates.json; record what happened vs what I predicted.
Writes reports/onboarding_results.{json,md}. Candidates already registered are skipped (not re-run)."""
import json, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pinned_docs.runlog import log_run
CAND = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/onboarding_candidates.json"
TAG = "" if len(sys.argv) <= 1 else "_" + CAND.stem.split("_")[-1]     # a second batch writes its own reports
cands = json.load(open(CAND))
done = {l["name"] for l in json.load(open(ROOT / "data/libraries.json"))["libraries"]}
rows = []
for c in cands:
    name = c["spec"].split("/")[-1].lower()
    if name in done: rows.append({**c, "outcome": "skipped (already registered)"}); continue
    t0 = time.time()
    try:
        p = subprocess.run([str(ROOT / ".venv/bin/pinned-docs"), "add", c["spec"]], cwd=ROOT, capture_output=True, text=True, timeout=1200)
        out = (p.stdout + p.stderr).strip(); rc = p.returncode
    except subprocess.TimeoutExpired:
        out, rc = "timed out after 1200s", 2
    outcome = "registered" if rc == 0 else ("refused" if out.startswith("REFUSED") else "error")
    row = {**c, "outcome": outcome, "seconds": round(time.time() - t0), "detail": out[:900]}
    if rc == 0:
        for k, pat in (("tag", r"registered \S+ at (\S+)"), ("tag_how", r"tag chosen: (\w+)"), ("docs", r"docs folder : (\S+)"),
                       ("pages", r"(\d+) pages"), ("words", r"(\d+) words"), ("suffixes", r"file types (\[[^\]]*\])")):
            m = re.search(pat, out); row[k] = m.group(1) if m else None
    rows.append(row); print(f"{c['spec']:34} predicted {c['expect']:10} -> {outcome:10} {row.get('docs','')} {row.get('pages','')}p", flush=True)
json.dump(rows, open(ROOT / f"reports/onboarding_results{TAG}.json", "w"), indent=1)
md = ["| Library | Predicted (confidence) | Outcome | Docs folder | Pages | Words | Tag (how) |", "|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['spec']} | {r['expect']} ({int(r['confidence']*100)}%) | {r['outcome']} | {r.get('docs') or ''} | {r.get('pages') or ''} | {r.get('words') or ''} | {r.get('tag') or ''} ({r.get('tag_how') or ''}) |")
md.append("\nRefusal reasons:\n"); md += [f"- **{r['spec']}**: {r['detail'].splitlines()[0][:260]}" for r in rows if r["outcome"] == "refused"]
(ROOT / f"reports/onboarding_results{TAG}.md").write_text("\n".join(md) + "\n")
ok = sum(r["outcome"] == "registered" for r in rows)
log_run("scripts/onboard_batch.py", f"{len(rows)} candidates: {ok} registered, {sum(r['outcome']=='refused' for r in rows)} refused, {sum(r['outcome']=='error' for r in rows)} error; `reports/onboarding_results{TAG}.md`")
