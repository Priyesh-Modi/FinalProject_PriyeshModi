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
