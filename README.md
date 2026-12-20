# Pinned Docs, Cited Answers

**Status: work in progress. Only what is marked "built" below exists.**

## 1. What it is
A command-line tool that answers coding questions from a library's official docs, pinned to one version, and checks its own answers: every claim must carry a word-for-word quote from the pinned snapshot, or the answer is rejected. First test library: Pydantic v2.14.1.

| Component | State |
|---|---|
| Snapshot loader + manifest (`src/pinned_docs/snapshot.py`) | built |
| Quote checker (`src/pinned_docs/quotes.py`) + mutation harness | built |
| BM25 retrieval, prompt contract, `ask` CLI via `claude -p` (one retry, then REJECTED) | built; 1 real question run so far, no eval yet |
| Version detection from `requirements.txt` | **not implemented yet** |
| Run-the-code check | **not implemented yet** |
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

## 4. Decisions
- **Exact match, no fuzzy matching.** A paraphrase passed off as a quote is the failure being targeted. Cost: harmless formatting differences are rejected (only whitespace is normalised).
- **4-word minimum quote.** Shorter strings match almost anywhere.
- **`claude -p`, not the API** (changed from the pitch, which said "Claude API"): the course forbids API keys. See FRICTIONAL.md.
- Dated record of choices and mistakes: `FRICTIONAL.md`. Run history: `RUN_LOG.md`.
