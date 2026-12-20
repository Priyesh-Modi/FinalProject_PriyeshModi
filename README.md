# Pinned Docs, Cited Answers

**Status: work in progress. Only what is marked "built" below exists.**

> **What a good answer from this tool does and does not guarantee.** `QUOTES_FOUND` means each quote was found word for word on the cited page of the pinned docs. It does **not** mean each claim is supported by its quote: in my Flask test, 8 of 16 such answers had at least one claim its quote did not fully back, and my warning checks caught half of those problems. Read the quotes. A plain model was as accurate as this tool on all three of my question sets; what this tool adds is a quoted source for each claim.

## 1. What it is
A command-line tool that answers coding questions from a library's official docs, pinned to one version, and checks its own answers: every claim must carry a word-for-word quote from the pinned snapshot, or the answer is rejected. First test library: Pydantic v2.14.1.

| Component | State |
|---|---|
| Snapshot loader + manifest (`src/pinned_docs/snapshot.py`) | built |
| Quote checker (`src/pinned_docs/quotes.py`) + mutation harness | built |
| BM25 retrieval, prompt contract, `ask` CLI via `claude -p` (one retry, then REJECTED) | built; 1 real question run so far, no eval yet |
| Version detection from `requirements.txt` | **not implemented yet** |
| Run-the-code check (`--run-code`, opt-in; `src/pinned_docs/coderun.py`) | built for pydantic and flask only; other libraries report `CODE_NOT_RUN` |
| Eval set and baseline comparison | **not implemented yet** |

## 2. How to run it (clean clone, no model, no network needed for tests)
```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest -q                                   # 15 tests, fixtures only
# needs a local Pydantic snapshot (see SNAPSHOT.md in the pitch repo for the clone command):
git clone --depth 1 --branch v2.14.1 https://github.com/pydantic/pydantic data/snapshots/pydantic-v2.14.1
.venv/bin/pinned-docs manifest data/snapshots/pydantic-v2.14.1
.venv/bin/python scripts/mutation_check.py data/snapshots/pydantic-v2.14.1 --n 300 --seed 7
```
Ask a question (needs a logged-in `claude`, no API key; uses your plan's usage):
```bash
.venv/bin/python scripts/fetch_snapshots.py --only pydantic
.venv/bin/pinned-docs ask --lib pydantic "What replaced the dict() method in Pydantic v2?"
```
Model steps call `claude -p` only. No API key is read or needed anywhere.

## 3. How it was validated (so far)
`scripts/mutation_check.py` samples real sentences from the snapshot (controls; must PASS), breaks each in a known way (mutants; must FAIL), and cites real text under the wrong page (must FAIL). Run 2026-12-20, snapshot content hash `5a47c69c…`, output in `reports/mutation.json`:

| Seed | Controls passed | Valid mutants caught |
|---|---|---|
| 7 | 300 / 300 | 1614 / 1614 |
| 99 | 300 / 300 | 1614 / 1614 |

Mutators: word swap, number change, negation, word insert, word drop, case change, wrong source page.

**Read this number correctly.** The checker is an exact-substring test, so catching text that is not in the page is close to tautological. The harness shows the checker has no false rejects on genuine quotes and no gaps in those seven error types. It does **not** show the answers are right. It cannot catch: a verbatim quote that does not support the claim, a verbatim quote that means the opposite in context, or a quote from the right page about the wrong version. The planned blind hand-check of 20 answers is what will test those, and it has not been done.

### Eval on Pydantic v2.14.1 (31 questions I wrote: 21 answerable, 10 traps), run 2026-12-20
Reproduce: `python scripts/validate_evalset.py data/eval/pydantic_v2.14.1.jsonl data/snapshots/pydantic` then `python scripts/run_eval.py --lib pydantic --eval data/eval/pydantic_v2.14.1.jsonl --mode both`. Raw replies: `reports/eval/`.

| | Keyword score | After my read of the answers |
|---|---|---|
| Agent (retrieval + quote check) | 29/31 | 29/31 (A19 wrong refusal from a retrieval miss; A21 rejected by my own strict rules) |
| Plain model, no docs | 31/31 | 30/31 (A18 confidently wrong; the keyword scorer passed it) |

A plain model was about as accurate as the agent here. This does **not** show the agent is more accurate. It shows the agent's answers come with checkable quotes, and the one baseline error had nothing to check it against. n=31, one library, written by me; the hand-check covered the opening of each baseline answer only. Quote-supports-claim is not checked (see A14 in FRICTIONAL.md).

**Held-out set** (`data/eval/pydantic_v2.14.1_heldout.jsonl`, 23 new questions from pages the dev set never used, committed before running, run once):

| | Keyword score | After my read of the answers |
|---|---|---|
| Agent | 23/23 | 22 correct, 1 partial (H08); in 4 of 17 answerable replies a claim went beyond its verbatim quote |
| Plain model | 19/23 | 23/23 (the 4 "fails" were scorer misses) |

Again the plain model was at least as accurate. **The status is `QUOTES_FOUND` (called VERIFIED in these earlier runs): every quote exists on the cited page. It does not mean each claim is supported by its quote.** Dev-set numbers above used the earlier quote rule/prompt.

### Second library: Flask 3.1.3 (23 questions, committed before running, run once, code frozen at `4673b27`)

| | Keyword score | After my read of the answers |
|---|---|---|
| Agent | 22/23 | 22/23 (F02: retrieval missed the config entry, so a wrong refusal) |
| Plain model | 19/23 | 23/23 (the 4 "fails" were scorer misses) |

The plain model has matched or beaten the agent on all three question sets. Across the 42 claims, I found 8 whose quote does not fully back them. The claim-vs-quote warnings flagged 13 claims and caught 4 of those 8 (they missed 4), so **recall was 50% on this clean set**; 9 of the 13 flags were fine in substance. In 8 of 16 verified answers, at least one claim was not fully backed by its quote.

### Run-the-code check
`pinned-docs ask --lib pydantic --run-code "..."` runs the answer's snippet in a throwaway venv with the library pinned to the exact version (e.g. `pydantic==2.14.1`), with `DeprecationWarning` treated as an error, in a temp directory with a stripped environment and a timeout. On macOS it runs inside `sandbox-exec` (no network, writes only in its own temp dir, reads only what Python needs); elsewhere `--run-code` refuses unless you pass `--allow-unsandboxed`. A static guard also refuses snippets that import `subprocess`/network modules, write files, call `eval`/`exec`/`open`, or start servers, but all five bypasses I tried got past that guard alone, which is why the OS sandbox exists. Use a container for untrusted input. A pass means "ran under that version without error", **not** "correct".

Known-answer tests (`tests/test_coderun.py`, network ones need `PINNED_NET_TESTS=1`): against real `pydantic==2.14.1`, `model_dump()` runs clean, the v1 `.dict()` is caught as a deprecation, and an invented `model_to_yaml()` is an error.
On the 33 snippets in my saved agent answers (`scripts/code_check_eval.py`, `reports/code_check_eval.json`): 26 ran OK, 3 need another package (`pytest`, `pydantic_settings`), 3 are doc fragments that use names they never define, 1 was refused as unsafe (`app.run()`). **None failed because of a wrong or deprecated API.** 3 of the 26 print and assert nothing, so they show only that the code imports and constructs. The answers were not written to trigger failures, so this does not show the check *would* catch a wrong answer in the wild; the known-answer tests do.

### Break attempt
`docs/BREAK_ATTEMPT.md`: four attacks. **The code guard failed 5 of 5 canary bypasses** (fixed with an OS sandbox on macOS; `--run-code` refuses without one). **The checker passes a claim that contradicts its own quote**, and **a fabricated quote can be replaced on retry by a real, unrelated one** (a content-overlap warning catches 77-98% of such mismatches, depending on how clever the attacker is). The live model resisted every false-premise, wrong-version and refusal-override prompt I tried (12 prompts).

### Claim-vs-quote warnings
(Pydantic numbers below are from the set the check was designed on and are optimistic; see the Flask numbers above.)
`src/pinned_docs/anchors.py` warns when a claim names something its quote does not contain, or when a quote ends mid-sentence. On the 85 claims in my saved answers, I read each flagged claim: 19 of 85 (22%) had a real evidence problem by my reading, 10 more were substantively fine but weakly quoted. It cannot show that a quote *supports* a claim, it missed at least one bad claim I knew of (H15 c2), and the labels are mine alone. Details: `FRICTIONAL.md`, `data/eval/anchor_labels.json`, `reports/anchor_eval.json`.

### Quote checker across 25 libraries
`reports/all_libraries.md`: for 25 Python-ecosystem libraries x 2 seeds, 0 of the genuine quotes were rejected and 0 broken quotes were missed. Near-tautological for text not on the page; see the caveat above.

## 4. Decisions
- **Exact match, no fuzzy matching.** A paraphrase passed off as a quote is the failure being targeted. Cost: harmless formatting differences are rejected (only whitespace is normalised).
- **4-word minimum quote.** Shorter strings match almost anywhere.
- **`claude -p`, not the API** (changed from the pitch, which said "Claude API"): the course forbids API keys. See FRICTIONAL.md.
- Dated record of choices and mistakes: `FRICTIONAL.md`. Run history: `RUN_LOG.md`.
