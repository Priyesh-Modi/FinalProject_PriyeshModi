# FRICTIONAL: honest log

## 2026-12-20
- **Project kept** from the pitch (Pinned Docs, Cited Answers). One change: the pitch said "Claude API"; the capstone bans API keys, so model calls will go through `claude -p`, and tests must run with recorded/mocked responses.
- **Built first** what the brief said comes first: the quote checker, plus snapshot loader.
- **My mutation harness was wrong, twice, before the checker was.**
  1. First run showed 66% of *genuine* quotes rejected and 100% of mutants caught. Both were artefacts: I had stripped Markdown characters from sentences, so the "controls" were no longer verbatim, and mutants derived from altered text would be caught even unmutated. A 100% catch rate that I had not tried to break would have gone in the README.
  2. After switching to raw text, 16/300 controls still failed: sentences were stitched across removed code fences. Fix: a sentinel at each fence, drop sentences containing it. Then 300/300 controls and 1614/1614 mutants on seeds 7 and 99.
  Lesson: check the controls before believing the catch rate.
- **Manifest tag bug:** `git describe --exact-match` returned `core-v2.50.1` for the v2.14.1 commit (two tags share it). Manifest now lists all tags at the commit.
- **Known gap, stated up front:** substring checking cannot detect a verbatim quote that does not support its claim. Needs the blind hand-check.

## 2026-12-20 (later): 25 libraries, then the agent
- **Scope:** your call: run on 25 real libraries (all Python ecosystem; none outside it). Django's docs are `.txt`, so the first fetch "succeeded" with 2 pages / 121 words. A clone success is not a plausibility check: fetch now flags snapshots under 5 pages or 5,000 words as `suspect_small`, and suffixes are per library.
- **Drift:** I spent a long stretch benchmarking the checker across libraries while no answering agent existed. Redirected to retrieval + agent.
- **Built:** BM25 over verbatim chunks, prompt contract, `claude -p --tools ""` with `ANTHROPIC_API_KEY` stripped from the child env, one retry with the checker's verdict fed back, then REJECTED (claims never shown). 27 offline tests with a scripted fake model.
- **First real run (Pydantic, dict() question):** VERIFIED, 1 attempt, right page ranked first.
- **Weakness found in that run:** the quote was a bare table row `| `dict()` | `model_dump()` |`. It passed the 4-word minimum only because `|` characters count as words, and the quote alone does not say which column is v1 and which is v2. Not fixed yet; options: count only alphanumeric tokens (would also reject this correct answer) or require the table header. Decision pending.

## 2026-12-20 (later still): eval set v0
- Wrote 31 Pydantic v2.14.1 questions by reading `docs/migration.md` myself: 21 answerable (each with a gold quote) and 10 traps (nonexistent API, nonexistent config, other library, undocumented, out of scope, other version).
- `scripts/validate_evalset.py` audits the set before scoring: every gold quote must be verbatim in its gold page and every trap's key term must appear nowhere in the snapshot. 0 violations. Four tests prove it fails on a bad quote, a trap whose term is in the docs, and duplicate ids.
- **Known weaknesses, stated before any scoring:** (1) all 21 answerable items come from one page (the migration guide), so this does not test retrieval across the docs; (2) the set is small and I wrote it, so the table will be a rough signal, not a measurement; (3) the planned scoring is keyword groups (`must_contain_any`), which can pass a wrong answer that mentions the right word and fail a right answer in other words. A blind hand-check of a sample must back it. The `HISTORY.md` changelog questions from the pitch are not written yet.

## 2026-12-20: first 5 eval questions (A01, A09, A14, T01, T05; agent and plain-model baseline)
- **Raw keyword scores:** agent 5/5, baseline 3/5. **I read every answer; those scores are wrong.**
  - Baseline A09 ("**not** converted") was a correct answer scored FAIL: bold markers split my keyword. Real scorer bug, fixed (strip `*` and backticks), test added.
  - Baseline T05 correctly said CACHES is a Django setting outside Pydantic, scored FAIL by the decline-phrase heuristic. Not tuned: the heuristic is why baseline trap scores need a hand check.
  - **Hand-checked on these 5: baseline 5/5, agent 5/5.** A current plain model is strong on this kind of question. If the agent's advantage is not accuracy, it is that every claim ships with a verifiable quote and a wrong answer gets rejected. The full set may or may not show an accuracy gap; 5 questions show none.
- **Agent flaw the checker did not catch (A14):** claim 3 says the engine "can be changed with the regex_engine config value", but its quote only says Pydantic uses the Rust crate by default. The quote is verbatim, so it passed; it does not support the claim's second half. This is the quote-supports-claim gap predicted in the README, now seen in a real run. A09's third claim ("applies to all validation decorators") has the same shape: verbatim, context-dependent.
- Agent refused both traps (T01, T05) on the first attempt.
