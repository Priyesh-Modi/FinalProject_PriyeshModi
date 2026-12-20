# Verified-data attestation

This file states what the project's output is built from. **It is a statement by the author, not a certification by a tool.** `scripts/ethics_gate.py` checks that the figures below still match their records; it does not and cannot attest honesty. The signature block at the end is for the human author and is **unsigned**.

## 1. The verified-vs-inferred boundary
Labels: **record** (a file in the repo or lock file), **script-output** (computed by a named script from a record), **local-evidence** (observed on this machine and saved), **external-source** (a pinned upstream repo), **model-inference** (text a model wrote), **your-input** (a human wrote or judged it), **missing** (the project cannot know it).

| Field or number the project emits | Label | Where it comes from, and what is *not* checked |
|---|---|---|
| Library, pinned tag, snapshot commit, page and word counts, content hash | external-source + script-output | `data/libraries.lock.json`, from `scripts/fetch_snapshots.py` (upstream git repo at that tag) |
| Retrieved chunks and their BM25 scores | script-output | `src/pinned_docs/retrieval.py`; saved in `output/runs/*.json` (gitignored) |
| Claim text | **model-inference** | written by `claude -p`; never shown as fact on its own |
| Quote text and source page | model-inference, existence checked | the quote is the model's output; `quotes.py` checks it appears verbatim on the cited page. It does **not** check the quote supports the claim |
| Status `QUOTES_FOUND` / `REJECTED` / `NO_CONTEXT` / `ERROR` | script-output | `agent.py`. `QUOTES_FOUND` means quotes exist, nothing more |
| Status `REFUSED` and the refusal sentence | **model-inference** | the model's claim that the docs are silent; **unchecked** (a retrieval miss also refuses) |
| Warnings (name not in quote, quote cut off, low overlap) | script-output (heuristic) | `anchors.py`; advisory; recall 4 to 5 of 8 real problems on Flask |
| Table header shown under a table-row quote | script-output | found by `quotes.py` in the page, not by the model |
| Code snippet | model-inference | `claude -p` |
| Code status (`CODE_OK`, ...) | script-output + local-evidence | `coderun.py`, run in a pinned venv; "ran" is not "correct" |
| Date, command, record path | script-output | `cli.py`, `RUN_LOG.md` |
| Eval answer keys (gold quotes, `must_contain_any`, trap terms) | **your-input** | written by me from the docs; gold quotes and trap terms audited against the docs by `validate_evalset.py` |
| Eval keyword scores | script-output | `scoring.py` over my keys; crude (a keyword can pass a wrong answer or miss a right one) |
| Hand-judged scores and evidence-problem labels | **your-input** | my reading of the answers; one labeller, not blind |
| Onboarding decisions: tag, docs folder, file types, page and word counts | script-output (heuristic) | `onboard.py`; the choice of docs folder can be wrong (3 defects found in the first run); the output prints it so a human can check |
| Version check: detected version, verdict (`MATCH`, `MINOR_DIFF`, `VERSION_MISMATCH`...) | script-output | `versions.py` reading the project's own dependency files; a range reveals what is allowed, not what is installed |
| Benchmark questions (`data/eval/auto/`) | **model-inference** | written by `claude -p` from doc passages; filtered by script (key sentence verbatim, no copied wording) |
| Benchmark key (the sentence that answers a question) | model-inference, existence checked | the sentence is verified verbatim in the docs; that it *answers* the question is the model's judgment, unchecked |
| Retrieval hit rates across 39 libraries | script-output | `retrieval_benchmark.py`; measures "is the source passage surfaced", not answer quality |
| Spot-check labels (supported / weak / wrong refusal) | **your-input** | my reading, labelled by Claude on the author's behalf, one labeller, not blind; the author should re-read them |
| Blind check of claim support (the author's ratings) | **your-input** | the author rated 45 claims in 20 answers from the quotes alone, before seeing my labels; agreement with mine 12 of 16, author stricter in all 4 disagreements, 3 of 4 controls caught (13 of 16 and 4 of 4 after the author corrected two lines as typos, not blind for those two); my "supported" labels elsewhere are upper bounds (`docs/blind_check/RESULT.md`) |
| Predictions about onboarding and whether they held | your-input | made by Claude before the run, outcomes marked by Claude (`PREDICTIONS.md`) |
| Repo, release and docs folder derived from a link | script-output + external-source | `links.py`; for Read the Docs the repo comes from that service's API (`repo` field); the output prints the decision; a branch link or `latest` means "latest release", not a pin |
| Changelog passages shown for history-type questions (default; `--no-history` turns them off) | script-output | `snapshot.load_changelogs`, `retrieval.history_intent`; the version in a claim often comes from a section title that is shown to the model but is not quotable text, which the warnings flag |
| The `not_covered` list printed with `--coverage` | model-output | the model's own statement of which parts of the question the excerpts do not answer; NOT checked against the docs and often over-reports (6 of 8 both-covered questions got a non-empty list in the test); `coverage.unaddressed_sentences` is a model-free, advisory check |
| Code from example files (`--examples`) | script-output | files from a folder outside the docs (FastAPI's `docs_src/`), read verbatim; near-identical variants (`_py39`, `_an_py310`) are collapsed to one, so the file shown may not be the variant a docs page names; a quote from one is verified against that file, not against any docs page |
| Commit pin: branch, commit hash, commit date | script-output + external-source | read from git when pinned (`--ref`); a snapshot, never a release; the version gate returns `UNPINNED_COMMIT` |
| Text of a Jupyter notebook page | script-output | `snapshot.ipynb_to_text`: cell sources only (markdown as written, code as fenced code), outputs ignored; a quote is verified against this converted text, not the raw `.ipynb` JSON; fidelity audited on TensorFlow's notebooks (`reports/notebook_audit.json`) |
| Auto-onboarding choices (tag pinned to your project's version, or the latest) | script-output (heuristic) | `onboard.py`, `versions.py`; printed before the answer so a human can check; a version range cannot reveal what is installed |
| `answered_on_second_pass` and the first pass's refusal | script-output | `agent.py`; the retried answer passes the same quote check as any other |
| Refusal-retry test outcomes (80 questions) | script-output | `scripts/retry_eval.py`, `reports/retry_eval_results.json`; questions are model-written, the rule was committed first |
| My reading of the 6 recovered answers | **your-input** | Claude's reading on the author's behalf, not blind, not re-read by the author |
| Autodoc exposure per library | script-output | `snapshot.autodoc_share`: pages with Sphinx autodoc or mkdocstrings directives; says nothing about whether a question hits one |
| "Is the claim true in the world", "does the quote support the claim" | **missing** | the project has no way to know either |
| The user's installed library version | script-output when `--project` is given, otherwise **missing** | `versions.py` reads the project's dependency files (a lockfile or exact pin gives a version; a range only says what is allowed). Without `--project` the CLI prints "version not checked" |
| Model identity and version behind `claude -p default` | **missing** | recorded as the string "claude -p default"; the actual model was not pinned or captured |

## 2. Every figure traces
Generated by `python3 scripts/ethics_gate.py --table`; the gate recomputes each `script-output` row from its record and fails if it no longer matches. `human-judgment` rows are my readings; the gate only checks that the stated value is written in the named record.

| ID | Figure | Value | Label | Source record |
|---|---|---|---|---|
| N01 | Pydantic v2.14.1 snapshot: pages | 91 | script-output | `reports/mutation/pydantic-seed7.json` |
| N02 | Pydantic v2.14.1 snapshot: words | 82272 | script-output | `reports/mutation/pydantic-seed7.json` |
| N03 | Mutation check, Pydantic seed 7: genuine quotes accepted | 300/300 | script-output | `reports/mutation/pydantic-seed7.json` |
| N04 | Mutation check, Pydantic seed 7: broken quotes caught | 1614/1614 | script-output | `reports/mutation/pydantic-seed7.json` |
| N05 | Mutation check, 25 libraries x 2 seeds | 50 runs, 0 rejected controls, 0 missed mutants | script-output | `reports/all_libraries.json` |
| N06 | Gold chunk in top 6 (model-free), dev set, before fixes | 19/21 | script-output | `reports/retrieval_before.txt` |
| N07 | Gold chunk in top 6 (model-free), dev set, after fixes | 20/21 | script-output | `reports/retrieval_after.txt` |
| N08 | Gold chunk in top 6 (model-free), Pydantic held-out | 15/17 | script-output | `reports/retrieval_heldout.txt` |
| N09 | Gold chunk in top 6 (model-free), Flask | 16/17 | script-output | `reports/retrieval_flask.txt` |
| N10a | Eval keyword score, agent, Pydantic dev (31) | 29/31 | script-output | `reports/eval/*/results.json` |
| N10b | Eval keyword score, plain model, Pydantic dev (31) | 29/31 | script-output | `reports/eval/*/results.json` |
| N11a | Eval keyword score, agent, Pydantic held-out (23) | 23/23 | script-output | `reports/eval/*/results.json` |
| N11b | Eval keyword score, plain model, Pydantic held-out (23) | 19/23 | script-output | `reports/eval/*/results.json` |
| N12a | Eval keyword score, agent, Flask (23) | 22/23 | script-output | `reports/eval/*/results.json` |
| N12b | Eval keyword score, plain model, Flask (23) | 19/23 | script-output | `reports/eval/*/results.json` |
| N13 | Anchor check: claims and flagged claims in the saved Pydantic runs | 85 claims, 27 flagged | script-output | `reports/anchor_eval.json` |
| N14 | Code check on saved agent snippets | 33 snippets: CODE_INCOMPLETE=3, CODE_MISSING_DEPENDENCY=3, CODE_OK=26, CODE_UNSAFE=1 | script-output | `reports/code_check_eval.json` |
| N15 | Flask run: claims and claims with a warning | 42 claims, 13 warned | script-output | `reports/eval/*flask/results.json` |
| N16 | Overlap warning at 0.15: real claims flagged | 7/127 | script-output | `reports/break/4c_relevance_overlap.txt` |
| N17 | Overlap warning at 0.15: same-page mismatches caught | 94/122 | script-output | `reports/break/4d_relevance_hard_case.txt` |
| N18 | Break attempt 1: guard bypasses and sandbox outcome | 5 of 5 passed the guard and ran before; 5 of 5 leaked nothing after the sandbox; canary file written after sandbox: no | script-output | `reports/break/1_guard_bypass.txt` |
| N19 | Test suite size | 90 tests collected | script-output | `pytest --collect-only` |
| H01 | Claims with a real evidence problem (my reading of flagged claims) | 19 claims with a real evidence problem | human-judgment | `data/eval/anchor_labels.json` |
| H02 | Dev set, agent, hand-judged | 29/31 | human-judgment | `FRICTIONAL.md` |
| H03 | Dev set, plain model, hand-judged (A18 wrong) | 30/31 | human-judgment | `FRICTIONAL.md` |
| H04 | Held-out, plain model, hand-judged | 23/23 | human-judgment | `FRICTIONAL.md` |
| H05 | Flask, agent and plain model, hand-judged | 22/23 and 23/23 | human-judgment | `FRICTIONAL.md` |
| H06 | Flask: real evidence problems and warnings' recall | 4 of 8 (50%) | human-judgment | `FRICTIONAL.md` |

Figures not in the ledger are not reported as results. If a figure appears in the README or portfolio that is not in this table, treat it as a defect.

## 3. Ethics gate
(a) **Privacy** and (b) **honesty** are run by `python3 scripts/ethics_gate.py --log`. Output of the last run is in `reports/ethics_gate.txt`. What it checks, in short: no secret-shaped strings, home paths, credential files, snapshots, venvs or generated output tracked or about to be committed; `.gitignore` covers them; code never reads an API key; every ledger figure matches its record; the docs still state those figures; no current doc calls an answer "verified"; the recipe/card pair matches the code; this file is not signed by a tool. **If any check fails, the run does not happen.**
Open items the gate reports as warnings, which are human decisions: the commit author identity is recorded in every commit and would be public; the attestation is unsigned.

## 4. Not covered
Claims about the real world (are the docs themselves right?), whether any answer is correct, answer quality beyond Pydantic, Flask and the four spot-checked libraries (django, fastify, mdbook, tornado); the quote checker was run on 25 libraries and retrieval measured on 39, model behaviour on other days, and the honesty of the author, which is what the signature is for.

## 5. Signature
I have read the figures above, checked the labels, and take responsibility for what this repository reports.

Signed by: ______________________  Date: ____________

*(Unsigned. The tool that generated this file may not sign it.)*
