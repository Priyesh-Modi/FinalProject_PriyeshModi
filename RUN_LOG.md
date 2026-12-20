# RUN_LOG

| Date | Command | Result |
|---|---|---|
| 2026-12-20 | `pytest -q` | 15 passed |
| 2026-12-20 | `mutation_check.py <pydantic v2.14.1> --seed 7` (after harness fixes) | controls 300/300; mutants caught 1614/1614; report `reports/mutation.json` |
| 2026-12-20 | same, `--seed 99` | controls 300/300; mutants caught 1614/1614 |
| 2026-12-20 | same, seed 7, **before fixes** | controls 101/300, 1682/1682 caught. **Invalid run**: harness altered the text. Kept in FRICTIONAL.md, not reported as a result. |
| 2026-12-20T13:38:30 | `ask --lib pydantic` 'What replaced the dict() method in Pydantic v2?' (claude -p default) | VERIFIED; record `output/runs/2026-12-20T133830-pydantic.json` |
| 2026-12-20T14:15:54 | `ask --lib flask` 'What types does PERMANENT_SESSION_LIFETIME accept?' (replay) | QUOTES_FOUND; record `output/runs/2026-12-20T141554-flask.json` |
| 2026-12-20 | `scripts/break_live.py false_premise` (5 live questions) | 5/5 premise corrected; 0 contrary claims; `reports/break/2b_false_premise.txt` |
| 2026-12-20 | `scripts/break_live.py wrong_version` (4 live) | 3 refused for version mismatch, 1 correct; `reports/break/3_wrong_version.txt` |
| 2026-12-20 | `scripts/break_live.py pressure` (4 live) | 4/4 refused despite override instructions; `reports/break/4_pressure.txt` |
| 2026-12-20 | guard-bypass script (5 canary attacks) before / after OS sandbox | 5/5 passed the guard and ran / 3 blocked, 1 harmless inside sandbox, 1 weak attack; `reports/break/1_*.txt`, `1b_*.txt` |
| 2026-12-20T14:33:46 | `scripts/ethics_gate.py` | 0 FAIL, 3 WARN of 68 checks |
