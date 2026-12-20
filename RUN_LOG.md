# RUN_LOG

| Date | Command | Result |
|---|---|---|
| 2026-12-20 | `pytest -q` | 15 passed |
| 2026-12-20 | `mutation_check.py <pydantic v2.14.1> --seed 7` (after harness fixes) | controls 300/300; mutants caught 1614/1614; report `reports/mutation.json` |
| 2026-12-20 | same, `--seed 99` | controls 300/300; mutants caught 1614/1614 |
| 2026-12-20 | same, seed 7, **before fixes** | controls 101/300, 1682/1682 caught. **Invalid run**: harness altered the text. Kept in FRICTIONAL.md, not reported as a result. |
| 2026-12-20T13:38:30 | `ask --lib pydantic` 'What replaced the dict() method in Pydantic v2?' (claude -p default) | VERIFIED; record `output/runs/2026-12-20T133830-pydantic.json` |
| 2026-12-20T14:15:54 | `ask --lib flask` 'What types does PERMANENT_SESSION_LIFETIME accept?' (replay) | QUOTES_FOUND; record `output/runs/2026-12-20T141554-flask.json` |
