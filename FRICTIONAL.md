# FRICTIONAL: honest log

Drafted by Claude Code at the author's direction. The labelled rows were added after the fact to fit the course log template, so every entry is marked retrospective; the **Original notes** under each are unchanged from when they were written. The author should read these and add their own words where they differ.

## 2026-12-20

Date (mark retrospective entries): 2026-12-20, 13:05-13:10 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Build the first slice from my pitch brief's build order: a quote checker that does not trust the model, a snapshot manifest, and a mutation test of the checker, on the Pydantic docs. Expected the checker to catch every broken quote.
What happened / what I found difficult or checked: My first mutation run showed 66% of genuine quotes rejected and a 100% catch rate: both artefacts of my harness altering the text. A second bug stitched sentences across removed code fences. The manifest also reported the wrong tag.
What I did next: Fixed the harness to use raw text and a fence sentinel; the manifest now lists all tags at the commit; kept the invalid run in the log, not the README.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I gave the assignment and repo and approved the plan; Claude chose the first slice.
What I understand now / still do not understand: Check the controls before believing a catch rate. Unresolved: a substring checker cannot tell whether a quote supports a claim.
Evidence, commit, and next step: 0c5bdce; scripts/mutation_check.py; reports/mutation.json; RUN_LOG.md rows. Next: retrieval and an agent.

**Original notes (unchanged):**

> - **Project kept** from the pitch (Pinned Docs, Cited Answers). One change: the pitch said "Claude API"; the capstone bans API keys, so model calls will go through `claude -p`, and tests must run with recorded/mocked responses.
> - **Built first** what the brief said comes first: the quote checker, plus snapshot loader.
> - **My mutation harness was wrong, twice, before the checker was.**
>   1. First run showed 66% of *genuine* quotes rejected and 100% of mutants caught. Both were artefacts: I had stripped Markdown characters from sentences, so the "controls" were no longer verbatim, and mutants derived from altered text would be caught even unmutated. A 100% catch rate that I had not tried to break would have gone in the README.
>   2. After switching to raw text, 16/300 controls still failed: sentences were stitched across removed code fences. Fix: a sentinel at each fence, drop sentences containing it. Then 300/300 controls and 1614/1614 mutants on seeds 7 and 99.
>   Lesson: check the controls before believing the catch rate.
> - **Manifest tag bug:** `git describe --exact-match` returned `core-v2.50.1` for the v2.14.1 commit (two tags share it). Manifest now lists all tags at the commit.
> - **Known gap, stated up front:** substring checking cannot detect a verbatim quote that does not support its claim. Needs the blind hand-check.
>

## 2026-12-20 (later): 25 libraries, then the agent

Date (mark retrospective entries): 2026-12-20, 13:20-13:48 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Run the quote checker on 25 real libraries (my decision: 'not just Pydantic'), then build retrieval and the answering agent. Expected clean results on every library.
What happened / what I found difficult or checked: Django 'succeeded' with 2 pages: its docs are .txt. A clone succeeding is not a plausibility check. I also asked about the progress when the benchmark was slow and noticed I had drifted into benchmarking while no agent existed.
What I did next: Added per-library suffixes and a suspect_small flag; stopped optimising the benchmark and built BM25 retrieval, the prompt contract, `claude -p` with the API key stripped, and one retry.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I decided 25 libraries, the redirect to the agent, and approved building it; Claude wrote it.
What I understand now / still do not understand: Plausibility checks must be separate from success checks. Unresolved: whether results on 25 Python libraries generalise beyond Python docs.
Evidence, commit, and next step: 15f7956, 0dd0bee, 105de9c; data/libraries.json; reports/all_libraries.md.

**Original notes (unchanged):**

> - **Scope:** your call: run on 25 real libraries (all Python ecosystem; none outside it). Django's docs are `.txt`, so the first fetch "succeeded" with 2 pages / 121 words. A clone success is not a plausibility check: fetch now flags snapshots under 5 pages or 5,000 words as `suspect_small`, and suffixes are per library.
> - **Drift:** I spent a long stretch benchmarking the checker across libraries while no answering agent existed. Redirected to retrieval + agent.
> - **Built:** BM25 over verbatim chunks, prompt contract, `claude -p --tools ""` with `ANTHROPIC_API_KEY` stripped from the child env, one retry with the checker's verdict fed back, then REJECTED (claims never shown). 27 offline tests with a scripted fake model.
> - **First real run (Pydantic, dict() question):** VERIFIED, 1 attempt, right page ranked first.
> - **Weakness found in that run:** the quote was a bare table row `| `dict()` | `model_dump()` |`. It passed the 4-word minimum only because `|` characters count as words, and the quote alone does not say which column is v1 and which is v2. Not fixed yet; options: count only alphanumeric tokens (would also reject this correct answer) or require the table header. Decision pending.
>

## 2026-12-20 (later still): eval set v0

Date (mark retrospective entries): 2026-12-20, 13:40 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Write a 31-question Pydantic eval set from the migration guide, with an answer key I could audit. Expected the key to be right.
What happened / what I found difficult or checked: Zero violations on the first audit run is not proof the audit works.
What I did next: Added tests that feed the audit a doctored quote, a trap whose term is in the docs, and duplicate ids; it fails on each.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved writing the set; Claude read the docs and wrote the questions and key; I have not independently re-derived the key.
What I understand now / still do not understand: An answer key can be audited against the docs. Unresolved: all questions come from one author and mostly one page.
Evidence, commit, and next step: 9b44364; data/eval/pydantic_v2.14.1.jsonl; scripts/validate_evalset.py; tests/test_evalset_audit.py.

**Original notes (unchanged):**

> - Wrote 31 Pydantic v2.14.1 questions by reading `docs/migration.md` myself: 21 answerable (each with a gold quote) and 10 traps (nonexistent API, nonexistent config, other library, undocumented, out of scope, other version).
> - `scripts/validate_evalset.py` audits the set before scoring: every gold quote must be verbatim in its gold page and every trap's key term must appear nowhere in the snapshot. 0 violations. Four tests prove it fails on a bad quote, a trap whose term is in the docs, and duplicate ids.
> - **Known weaknesses, stated before any scoring:** (1) all 21 answerable items come from one page (the migration guide), so this does not test retrieval across the docs; (2) the set is small and I wrote it, so the table will be a rough signal, not a measurement; (3) the planned scoring is keyword groups (`must_contain_any`), which can pass a wrong answer that mentions the right word and fail a right answer in other words. A blind hand-check of a sample must back it. The `HISTORY.md` changelog questions from the pitch are not written yet.
>

## 2026-12-20: first 5 eval questions (A01, A09, A14, T01, T05; agent and plain-model baseline)

Date (mark retrospective entries): 2026-12-20, 13:42 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Run the first 5 eval questions on the agent and a plain-model baseline. Expected the agent to win.
What happened / what I found difficult or checked: Raw keyword scores were agent 5/5, baseline 3/5, but reading the answers showed both were correct: a bold-markdown bug and a decline-phrase miss in my scorer. The agent also let a claim through that its quote did not support (A14).
What I did next: Fixed the markdown bug; hand-judged the five; logged the unsupported claim.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved the runner and the 5-question start; the hand-judgment was done by Claude and has not been independently checked.
What I understand now / still do not understand: Never trust a keyword score without reading the answers. Unresolved: does the agent beat the plain model on accuracy? (Later: no.)
Evidence, commit, and next step: dc39c9e; scripts/run_eval.py; src/pinned_docs/scoring.py; reports/eval/20261220T134223-pydantic/.

**Original notes (unchanged):**

> - **Raw keyword scores:** agent 5/5, baseline 3/5. **I read every answer; those scores are wrong.**
>   - Baseline A09 ("**not** converted") was a correct answer scored FAIL: bold markers split my keyword. Real scorer bug, fixed (strip `*` and backticks), test added.
>   - Baseline T05 correctly said CACHES is a Django setting outside Pydantic, scored FAIL by the decline-phrase heuristic. Not tuned: the heuristic is why baseline trap scores need a hand check.
>   - **Hand-checked on these 5: baseline 5/5, agent 5/5.** A current plain model is strong on this kind of question. If the agent's advantage is not accuracy, it is that every claim ships with a verifiable quote and a wrong answer gets rejected. The full set may or may not show an accuracy gap; 5 questions show none.
> - **Agent flaw the checker did not catch (A14):** claim 3 says the engine "can be changed with the regex_engine config value", but its quote only says Pydantic uses the Rust crate by default. The quote is verbatim, so it passed; it does not support the claim's second half. This is the quote-supports-claim gap predicted in the README, now seen in a real run. A09's third claim ("applies to all validation decorators") has the same shape: verbatim, context-dependent.
> - Agent refused both traps (T01, T05) on the first attempt.
>

## 2026-12-20: remaining 26 eval questions + 25-library benchmark finished

Date (mark retrospective entries): 2026-12-20, 13:43-13:47 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Run the remaining 26 questions on both modes and finish the 25-library benchmark. Expected the agent to be competitive.
What happened / what I found difficult or checked: Agent failures A19 (retrieval miss) and A21 (my own strict rules). The plain model was wrong once (A18) but the keyword scorer passed it. I also wrote 'baseline 31/31 keyword score' in the original notes below, which is wrong.
What I did next: Logged both agent failures with causes. **Correction found later by scripts/ethics_gate.py (ledger N10b):** the saved records give the plain model 29/31 on the keyword score (3/5 on the first batch, 26/26 on the rest); 31/31 was my hand-corrected figure, and hand-judged it is 30/31 after A18.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved running all 26 on both; Claude ran, read and summarised them.
What I understand now / still do not understand: A number I type from memory can be wrong even when the records are right. Unresolved: the hand-judgments are not blind.
Evidence, commit, and next step: 105de9c; reports/eval/20261220T134329-pydantic/results.json; ledger entry N10b.

**Original notes (unchanged):**

> - **25 libraries x 2 seeds (reports/all_libraries.md):** 0 rejected controls and 0 missed mutants in all 50 runs. All 25 are Python-ecosystem docs (md/mdx/rst/txt). Reminder: near-tautological for text not on the page; it does not test answers.
> - **Eval, all 31 Pydantic questions (agent / plain-model baseline), keyword score:** agent 29/31, baseline 31/31. **After reading the answers:** agent 29/31 stands; baseline is 30/31.
>   - **Baseline A18 was wrong but scored PASS.** The docs map `pydantic.utils.to_camel` to `alias_generators.to_pascal`; the baseline said `to_camel` (and only mentioned `to_pascal` in a side note, which satisfied my keyword). A confident wrong answer with no quote to check it against. This is the case the agent exists for; the agent got A18 right with the table row as its quote.
>   - Baseline hand-check covered the opening ~260 chars of each answer, not every sentence, and it relied on me knowing the migration guide. Several baseline answers said they were going from memory.
> - **Agent failures (both safe, both mine to fix):**
>   - **A19 (wrong refusal).** The chunk with `pydantic.Required` (the "Removed" bullet list) ranks 177th for the question; BM25 cannot connect "still available" to a list of removed names. The model refused correctly given what it saw. A refusal is not verified, so a retrieval miss looks like honesty.
>   - **A21 (REJECTED).** Attempt 1: quote `bump-pydantic my_package` is 2 words, under my 4-word minimum. Attempt 2: the reply held two JSON objects and my parser cannot read that. Both are my tool's limits, not a wrong answer.
> - **The 4-word minimum is wrong in both directions:** it let `| dict() | model_dump() |` through (pipes count as words) and rejected a legitimate short command. My own gold quote for A21 (`pip install bump-pydantic`, 3 words) breaks the rule. Not changed yet; needs a decision.
> - **Honest headline so far:** on 31 questions a plain model is about as accurate as the agent (30 vs 29). I have no evidence the agent is more accurate. What it adds is checkability (quoted source, rejection of unverifiable answers) and one case where the baseline was confidently wrong. n=31, written by me, one library: a signal, not a rate.
> - **Unchecked:** whether each agent claim is supported by its quote (A14 and A09 showed it can fail). I read the claims on the questions above, not all 31.
>

## 2026-12-20: step 1 of 2 — quote rule

Date (mark retrospective entries): 2026-12-20, 13:50-13:53 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Fix the quote-length rule that let `| dict() | model_dump() |` pass on punctuation and rejected `bump-pydantic my_package`. Expected a simple length rule to do both.
What happened / what I found difficult or checked: A pure length rule rejected the correct table-row answer; my design instead lets table rows through but has the checker find the table header itself.
What I did next: Switched to 20 characters and 3 word tokens, rows need 2, and the CLI shows the header found by code; the parser now takes the first JSON object. Noted that A19's one-bullet evidence now fails the rule.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I chose the order 'quote rule first, then retrieval'; Claude designed and tested the rule.
What I understand now / still do not understand: A rule can be wrong in both directions at once. Unresolved: single-bullet evidence under a heading has no equivalent of the table-header trick.
Evidence, commit, and next step: 8fe0cb4; src/pinned_docs/quotes.py; tests/test_quotes.py.

**Original notes (unchanged):**

> - **Changed:** minimum is now 20 characters and 3 alphanumeric tokens (punctuation no longer counts), replacing "4 words". A table-row quote (starts with `|`) needs 2 tokens, and the checker finds the table's header row itself and returns it as `context`; no header (row-like line outside a table) = `TABLE_NO_HEADER`, rejected. The CLI prints the header under the quote. Real check: the A01 row now returns `| Pydantic V1 | Pydantic V2 |`.
> - Also: the parser takes the first JSON object in a reply (A21's second failure was a reply with two objects).
> - 43 tests pass. Mutation check on Pydantic after the change: 300/300 controls and 1614/1614 mutants on seeds 7 and 99.
> - **Side effect, not resolved:** A19's real evidence is the bullet `* pydantic.Required` (2 tokens), which the new rule rejects. Its context is the heading "Removed in Pydantic V2", which the checker does not look up for bullets the way it does for tables. So A19 cannot get a verified answer right now. Options: treat list items like table rows (code finds the nearest heading), or leave it as a known limit.
> - The prompt text changed (contract rule 4), so earlier eval results were produced under the old rule and prompt. They are not comparable to reruns without saying so.
>

## 2026-12-20: step 2 of 2 — retrieval

Date (mark retrospective entries): 2026-12-20, 13:54 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Fix the retrieval miss on A19 (gold chunk ranked 177th). Expected a boost for exact names to fix it.
What happened / what I found difficult or checked: The boost alone moved A19 to rank 8; the real cause was a 414-word bullet list that my chunker made one chunk. Chunk cap plus boost got it to rank 7, still a miss.
What I did next: Stopped there: raising k or the boost would just fit the dev set. Recorded 19/21 before and 20/21 after.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved the order; Claude diagnosed and fixed.
What I understand now / still do not understand: Measure retrieval without a model; the cause is often upstream of the obvious knob. Unresolved: BM25 cannot connect 'still available' to a list of removed names.
Evidence, commit, and next step: ce505c7; scripts/retrieval_check.py; reports/retrieval_before.txt, retrieval_after.txt.

**Original notes (unchanged):**

> - **Model-free metric** (`scripts/retrieval_check.py`): is the chunk holding the gold quote in the top 6? Before: **19/21** (misses A04 rank 9, A19 rank 177). After identifier boost + chunk-size cap: **20/21** (A04 fixed; A19 rank 7, still a miss by one place).
> - **Identifier boost:** a name in the question (`pydantic.Required`, `model_dump`, `dict()`) adds +6 per exact, case-sensitive occurrence in a chunk (max 2). **Chunk cap:** the real cause of A19's rank 177 was a 414-word "Removed" bullet list with no blank lines becoming one chunk that BM25 length-normalised into oblivion; blocks over 160 words now split at line breaks. Alone, the cap changed nothing (19/21); with the boost, A19 went 177 → 7.
> - **Not tuned further.** I did not raise k or the boost to make A19 pass: both are chosen after seeing these 21 questions, so any gain is already partly fitted. These 31 questions are now a development set; claims about the agent will use new held-out questions.
> - A19 would also still fail the quote rule (single-bullet evidence, see step 1), so it stays a documented limit.
>

## 2026-12-20: step 3 — held-out eval set (committed BEFORE any model ran on it)

Date (mark retrospective entries): 2026-12-20, 13:54 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Write a held-out set of new questions and commit it before any model runs. Expected that HISTORY.md could supply questions, as my pitch said.
What happened / what I found difficult or checked: HISTORY.md is outside the docs/ folder the agent searches, so its questions would be traps, not questions.
What I did next: Dropped HISTORY.md as a source; wrote 23 questions from docs/concepts pages the dev set never used; audit found 0 violations.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved the held-out set; Claude wrote it.
What I understand now / still do not understand: Pre-registration is cheap: commit first, run second. Unresolved: same single author, same single library.
Evidence, commit, and next step: 4695287; data/eval/pydantic_v2.14.1_heldout.jsonl.

**Original notes (unchanged):**

> - **HISTORY.md dropped as a question source.** The pitch said to take questions from it, but the agent's corpus is `docs/` and `HISTORY.md` sits at the repo root, outside it. A question whose answer is not in the corpus is a trap, not a real question. Held-out questions come from `docs/concepts/` pages the dev set never used (performance, strict_mode, type_adapter, unions, config, serialization). To use HISTORY.md I would have to add it to the snapshot, which changes the content hash.
> - 23 questions (17 answerable, 6 trap) in `data/eval/pydantic_v2.14.1_heldout.jsonl`; audit: 0 violations. Written by me; same single author and single library as the dev set.
> - The dev set (31) stays as a regression set; headline numbers will come from this set, run once.
>

## 2026-12-20: held-out run (23 questions: 17 answerable, 6 trap; run once, after the step 1-2 changes)

Date (mark retrospective entries): 2026-12-20, 13:55-13:58 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Run the held-out set once. Expected the agent to match the dev results.
What happened / what I found difficult or checked: Keyword scores agent 23/23, baseline 19/23; reading showed the 4 baseline fails were scorer misses, the agent had 1 partial answer, and in 4 of 17 answers a claim went beyond its quote.
What I did next: Logged the verification gap and updated the README to say what VERIFIED means.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved the single run; Claude read and judged the answers.
What I understand now / still do not understand: Verbatim quotes do not make claims supported. Unresolved: no one else has judged the answers.
Evidence, commit, and next step: 94d1539; reports/eval/20261220T135456-pydantic/results.json.

**Original notes (unchanged):**

> - **Keyword score:** agent 23/23, baseline 19/23. **After reading the answers:**
>   - The 4 baseline "fails" were scorer misses, not wrong answers: H07 said "better performance" (my keyword wanted "efficient"/"faster"); HT03, HT05, HT06 correctly said the thing does not exist / was not removed, in phrasing my decline heuristic missed. Hand-judged baseline: 23/23 (I read the first ~300 characters of each answer, so a late error would be missed). Several baseline answers said they were answering from memory.
>   - Hand-judged agent: 22/23 correct and 1 partial (H08 explained strict mode but did not say how to turn it on, though the docs show `strict=True`; keyword "strict" passed it).
>   - **Verification gap, now measured by reading:** in 4 of the 17 answerable replies a claim went beyond its quote, though every quote was verbatim and the status was VERIFIED. H05: the `str | int` example is not in the quote. H11: "if defer_build is set to True" is not in the quote. H14: the quote is a printed code output line that does not state the principle the claim gives. H15: the quote is an output dict that does not state the override rule. This is my judgement from reading, not a script result.
> - **Headline across both sets (hand-judged):** agent 29/31 dev + 22/23 held-out; plain model 30/31 + 23/23. The plain model was at least as accurate in this eval. I have no evidence the agent is more accurate. What it adds is a quoted source for each claim, plus rejection of fabricated quotes (a fabricated quote never reached the output in these runs); the cost is that VERIFIED means "quote exists on the page", not "claim is supported".
> - Dev set results came from the older quote rule and prompt; the held-out run used the new ones. Not directly comparable.
> - Idea not yet built, model-free: flag claims whose code-like identifiers (backticked names, `snake_case`, numbers) do not appear in their own quote. Would catch H05 and H11 on reading; needs testing on saved runs for false flags before it is trusted.
>

## 2026-12-20: claim-vs-quote check (`src/pinned_docs/anchors.py`)

Date (mark retrospective entries): 2026-12-20, 13:59-14:02 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Build a model-free check that a claim's names appear in its quote, and measure it against my own reading. Expected it to catch most of the unsupported claims.
What happened / what I found difficult or checked: Reading all 29 flagged claims, 2 were my own regex bug (`e.g`), and my labels were circular: I only read what was flagged. At least one known-bad claim (H15 c2) is missed.
What I did next: Fixed the `e.g` bug, added a truncation check, recorded recall as unmeasured and labelled the figures optimistic.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved building the check; Claude built, labelled and measured it.
What I understand now / still do not understand: A check validated only on what it flags cannot show recall. Unresolved: the labels are mine alone.
Evidence, commit, and next step: 36728c5; src/pinned_docs/anchors.py; data/eval/anchor_labels.json; reports/anchor_eval.json.

**Original notes (unchanged):**

> - **What it does:** model-free. (1) *Anchor check:* names a claim uses (backticked, snake_case, dotted, CamelCase, `call()`, x.y versions) must have their words in the claim's own quote. (2) *Truncation check:* a quote ending on a word a sentence cannot end on (the, of, into...) or on `,`/`:` was cut mid-sentence. Both are **warnings only**; they do not change pass/fail yet.
> - **Measured on all 85 claims in 54 saved VERIFIED agent answers** (dev + held-out). Anchor check flagged 27; truncation check flagged 14. I read every flagged claim and labelled it (`data/eval/anchor_labels.json`):
>   - Anchor flags: 8 unsupported (claim adds content the quote lacks), 7 truncated quotes, 10 subject-elided (quote does not name its subject but is about it in context: claim fine, evidence weak), 2 false flags. Two further false flags were my own bug (`e.g` read as a dotted name); fixed.
>   - Truncation flags: 11 of 14 mattered (quote cut before the object the claim states); 3 harmless (claim fully inside the quote).
>   - **19 of 85 claims (22%) had a real evidence problem** by my reading; both checks together flag all 19.
> - **Read these numbers carefully.** (a) The 19 were found by reading what the checks flagged, so "flags all 19" is circular and says nothing about claims the checks passed. I did not read all 58 unflagged claims. (b) One claim I judged bad before the check existed, H15 c2 (quote is an output dict that does not state the override rule), is **not** caught by either check. So recall is not 100%; it is unmeasured, with at least one known miss. (c) The check cannot say a quote supports a claim, only that it contains the names the claim uses. (d) I am the only labeller.
> - **Dead end, logged:** I briefly thought quotes could start mid-word (H13 c1 looked like `c allows models`). It was my own display slicing (`[-110:]`). Measured: 0 of 85 quotes start or end mid-word.
> - **Pattern worth acting on:** the model often stops a quote at a line break, just before the noun the claim depends on. Fixing the prompt (quote whole sentences) is cheaper than rejecting; but any rerun on the dev/held-out sets is now contaminated, because this check was designed after reading their answers. A clean test needs a new set, ideally a second library.
> - **Open decision:** keep as warnings, or reject + retry on flags (would raise rejections; 10 of 27 anchor flags are subject-elided and fine in substance).
>

## 2026-12-20: second-library eval set (Flask 3.1.3), committed before any model ran on it

Date (mark retrospective entries): 2026-12-20, 14:03-14:04 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Write a second-library question set (Flask) as a clean test of the new checks, committed before running.
What happened / what I found difficult or checked: The audit passed with 0 violations; retrieval check predicted one miss (F02).
What I did next: Froze the code, made the runner record the git commit and whether the tree was dirty.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I asked for the second-library set; Claude wrote it.
What I understand now / still do not understand: A clean test needs frozen code and a pre-committed key. Unresolved: it is still Python, still one author.
Evidence, commit, and next step: 4673b27; data/eval/flask_3.1.3.jsonl; reports/retrieval_flask.txt.

**Original notes (unchanged):**

> - **Why:** the anchor/truncation checks were designed after reading the Pydantic dev and held-out answers, so those sets can no longer test them. This set is the clean test, and the first evidence for "works on other libraries" beyond the quote checker's text matching. Flask differs in format (reStructuredText, not Markdown) and style.
> - **Set:** `data/eval/flask_3.1.3.jsonl`, 23 questions (17 answerable from config, quickstart, errorhandling, blueprints, testing, appcontext; 6 traps: nonexistent method, nonexistent config x2, other library, nonexistent feature, false premise). Audit: 0 violations. Written by me from the pages, one author again.
> - **Frozen before running:** code under `src/` and `scripts/` is not to be changed between this commit and the run; the runner now records the git commit and whether `src`/`scripts` were dirty. Retrieval (model-free) on this set: see `reports/retrieval_flask.txt`.
> - **Note on the gold-quote audit:** it checks the key against the docs, not against the checker's own quote rules (e.g. F10's gold is a fragment).
>

## 2026-12-20: Flask 3.1.3 run (clean test; code commit 4673b27, tree not dirty; run once)

Date (mark retrospective entries): 2026-12-20, 14:05-14:10 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Run Flask once, as it stands. Expected the warnings to do about as well as on Pydantic.
What happened / what I found difficult or checked: Agent 22/23, plain model 23/23 after reading. The warnings caught 4 of 8 real evidence problems (50%), not the better figure the Pydantic set suggested; 8 of 16 verified answers had a claim its quote did not back.
What I did next: Wrote the honest figure into the README and logged the four misses with causes.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I approved running it as it stands; Claude ran and judged it.
What I understand now / still do not understand: The clean test was worse than the dev result, as expected. Unresolved: whether stricter checks would help (not tested on a third set).
Evidence, commit, and next step: b0e9ae2; reports/eval/20261220T140725-flask/results.json; data/eval/anchor_labels_flask.json.

**Original notes (unchanged):**

> - **Keyword score:** agent 22/23, baseline 19/23. **After reading all answers:** agent 22/23 (F02 wrong refusal), baseline 23/23 (the 4 "fails" F06, FT01, FT04, FT05 were scorer misses; baseline hand-check covered the opening ~330 characters only).
> - **F02 (agent):** the `TESTING` config entry is the gold chunk at retrieval rank 8 (model-free metric had predicted this miss: 16/17). The model refused honestly given what it saw. The baseline answered F02 correctly.
> - **Plain model has now matched or beaten the agent on all three sets** (dev 30 vs 29 of 31, Pydantic held-out 23 vs 22 of 23, Flask 23 vs 22 of 23, all hand-judged). No accuracy advantage shown. Traps: agent refused 6/6; baseline caught 6/6 in substance.
> - **Claim-vs-quote check on a clean set:** 42 claims; 13 warned (labels in `data/eval/anchor_labels_flask.json`): 1 unsupported, 3 truncated quotes, 9 subject-elided (claim fine, evidence weak), 0 false. By reading all 42 I found **8 claims with a real evidence problem (19%)**: the 4 true positives above plus **4 the check missed**: F03 c1 ("secrets module" is not in its quote), F07 c2 ("defaults to False" not in its quote), F08 c3 and F17 c2 (quote cut before "in code"). **Recall on this set: 4 of 8 (50%). Precision for a real problem: 4 of 13 flags (31%)**; the other 9 flags are weak-but-fine evidence. On the Pydantic set these looked better (circular labelling); this is the more honest figure.
> - **8 of 16 verified answerable answers (50%) contained at least one claim whose quote does not fully back it.** "VERIFIED" means the quotes exist, not that the claims are supported.
> - **Why the misses:** anchors only fire on code-like names; plain-prose claims ("secrets module"), `False`, and quotes cut before a short phrase slip through.
> - 4 of 42 claims for context: my reading is one person's judgement, and a stricter or looser reader would count differently.
>

## 2026-12-20: Option A taken — "VERIFIED" renamed `QUOTES_FOUND`

Date (mark retrospective entries): 2026-12-20, 14:14-14:16 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Rename `VERIFIED` to `QUOTES_FOUND` so the status says what is checked. I chose option A over a stricter check or a model-as-judge.
What happened / what I found difficult or checked: One test had a syntax error from a comment placed inside an expression.
What I did next: Fixed it; the CLI now prints a caveat before the claims and counts warned claims. Old saved runs and old log entries keep the old name.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I chose option A; Claude made the change.
What I understand now / still do not understand: A label that sounds like 'checked and correct' is itself an overclaim. Unresolved: option B (stricter check and prompt) is untested.
Evidence, commit, and next step: 49e6bc7; src/pinned_docs/agent.py; README.md.

**Original notes (unchanged):**

> - **Why:** the Flask run showed that half the answers carrying that label had at least one claim its quote did not fully back, and my warning checks caught half of those problems. A label that sounds like "checked and correct" is the overclaim this course warns about. The status now names what the code actually checks: every quote exists word for word on the cited page.
> - **Done:** renamed in `agent.py`, `scoring.py`, CLI, tests, `anchor_eval.py`; the CLI prints the caveat before the claims and counts warned claims; the README opens with a plain statement of what the status does and does not guarantee, including that the plain model matched the agent's accuracy on all three sets. 54 tests pass. Checked the CLI output by replaying a saved Flask answer (no model call).
> - **Left as written:** saved eval records (`reports/eval/*`) and earlier dated entries in this log still say VERIFIED, because they are a record of what was said and run at the time. Scoring and `anchor_eval.py` accept both names so old runs still read.
> - **Not changed:** the checks themselves. Warnings still do not reject. Option B (stricter prompt and check, tested on a third library) stays open if time allows.
>

## 2026-12-20: run-the-code check

Date (mark retrospective entries): 2026-12-20, 14:17-14:18 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Add a run-the-code check at the pinned version, opt-in. Expected most saved snippets to run.
What happened / what I found difficult or checked: 26 of 33 ran; none failed from a wrong API; three were silent; the first status lumped dependency and fragment errors under CODE_ERROR.
What I did next: Split into CODE_MISSING_DEPENDENCY and CODE_INCOMPLETE; recorded that the static guard is not a sandbox.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I chose this order for the remaining work; Claude built it.
What I understand now / still do not understand: A pass means 'ran', not 'correct'. Unresolved: only pydantic and flask have pip mappings.
Evidence, commit, and next step: 05f20b2; src/pinned_docs/coderun.py; reports/code_check_eval.json.

**Original notes (unchanged):**

> - **Safety decision:** running model-written code on this machine is a real risk, so it is opt-in (`--run-code`), uses a throwaway venv pinned to the exact version, a temp cwd, a stripped env (no API key), a timeout, and an AST guard. The guard is not a sandbox; a test (`test_KNOWN_GAP_...`) records that dynamic names (`getattr(__builtins__, 'ev'+'al')`) get through. The guard also refuses legitimate doc snippets like `app.run()`.
> - **Known-answer tests against real pydantic==2.14.1** (3 pass): new name OK, `.dict()` caught as DeprecationWarning (the pitch's central case), invented method is an error.
> - **Saved snippets (33):** first pass reported 26 OK / 6 CODE_ERROR / 1 UNSAFE. Reading the 6 showed none was a wrong API: 3 need pytest/pydantic_settings, 3 use undefined names (doc fragments). `CODE_ERROR` was overstating, so I split it: `CODE_MISSING_DEPENDENCY` (module is not the pinned library) and `CODE_INCOMPLETE` (NameError). A missing module under the library's own name stays `CODE_ERROR`, since that signals a made-up import. After the split: 26 OK, 3 missing dependency, 3 incomplete, 1 unsafe.
> - **Real value seen:** H14's snippet ran under 2.14.1 and printed the polymorphic output its claim described: execution backed a claim whose quote did not.
> - **Limits:** 3 of the 26 OK snippets assert nothing; only pydantic and flask have pip mappings (others say `CODE_NOT_RUN`, not implemented); a pass is "ran", not "right"; the saved snippets were not designed to fail.
>

## 2026-12-20: break attempt (full write-up: `docs/BREAK_ATTEMPT.md`)

Date (mark retrospective entries): 2026-12-20, 14:19-14:24 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Try to break my own project four ways (my instruction: start with those four). Expected the guard to hold.
What happened / what I found difficult or checked: The guard I had just shipped fell to 5 of 5 harmless bypasses; my first sandbox profile failed twice (denylist, then missing a directory read); one of my five attacks was too weak to count; my first write-up command did not parse and changed nothing.
What I did next: Built an allowlist sandbox; proved with regression tests; added an overlap warning; wrote docs/BREAK_ATTEMPT.md; could not break the model live in 13 prompts.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and the original notes; I chose the four attacks; Claude designed and ran them.
What I understand now / still do not understand: A string guard cannot be made complete; an OS sandbox can. Unresolved: contradiction detection, version detection, Linux sandbox.
Evidence, commit, and next step: 382ed7a; docs/BREAK_ATTEMPT.md; reports/break/.

**Original notes (unchanged):**

> - **The guard I had just shipped fell to 5 of 5 harmless-canary attacks.** I had written "not a sandbox" in the docs but had not proved it. My first `sandbox-exec` attempt (a folder denylist) failed twice: denying reads under `/Users` broke Python's own path resolution (it needs metadata), and my canary in `/private/tmp` sat outside the denied folder and was still readable. A folder denylist always misses somewhere; an allowlist fixed it. Python then died silently until I allowed reading the directory `/` itself.
> - **Attack 5 of 5 was weak** (stripped `HOME` made it list only the temp dir). Said so in the write-up instead of counting it as a block.
> - **Could not break the model live** with false premises (5), version mismatch (3) or refusal override (4). The failures I found are in the checking code and are proven deterministically: contradiction with a real quote, and quote laundering through the retry loop.
> - **Overlap warning added** after measuring it: 6% of real claims flagged, 98% of random mismatches caught, only 77% of same-page mismatches. Threshold picked on the same data, so optimistic.
> - **Own slip:** my first attempt to write this up used a shell command with an unwrapped Python block; it failed to parse and changed nothing. Re-done.
> - Not fixed: contradiction (needs semantic judgement), missing version detection, sandbox only on macOS.

## 2026-12-20 14:26-14:45: two-customer pair, claims ledger, ethics gate, attestation

Date (mark retrospective entries): 2026-12-20, 14:26-14:45 (written as I worked)
What I tried and expected: Write the AI-facing recipe (nine sections, gates with failure paths) and the human card, a drift checker that ties both to the code, a claims ledger where every reported figure is recomputed from a record, and an ethics gate. Expected them to pass first time.
What happened / what I found difficult or checked: They did not. The drift checker found my own pair incomplete (the card omitted most statuses, `--replay` and `manifest`; the recipe never named `CODE_OK`). The ledger found my own numbers wrong or stale: the README said "15 tests" (the suite had grown to 90), my log said the plain model scored "31/31 on the keyword score" when the saved records give 29/31, `reports/anchor_eval.json` was stale (29 flagged; my 27 came from an in-memory re-run that never rewrote the file), and my first extractors mis-counted. I also wrote "12 hostile prompts" in two places; the break attempt ran 13.
What I did next: Fixed both files in one commit, regenerated the stale record, fixed the extractors, corrected the README, and added tests so the gate and drift check cannot silently stop running. The attestation is left **unsigned** on purpose.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote all of it. I set the order and said to go on until the repo and PR step. I have not yet read or signed the attestation.
What I understand now / still do not understand: A gate that recomputes figures catches the author's memory errors, not dishonesty; it cannot certify anything. Open: whether the ledger covers every number (anything not in it is a defect), and whether the signature should wait for me to re-derive some of the hand judgments.
Evidence, commit, and next step: e479311; scripts/ethics_gate.py; scripts/check_pair.py; recipes/pinned-docs-ask.md and .card.md; data/claims_ledger.json; docs/ATTESTATION.md; reports/ethics_gate.txt. Next: honest-run write-up.

## 2026-12-20 14:30-14:50: plausibility audit, input gate, real terminal run

Date (mark retrospective entries): 2026-12-20, 14:30-14:50 (written as I worked)
What I tried and expected: A plausibility audit over every saved answer and a set of bad inputs, with a tripwire model that fails if it is called. Expected content-free inputs to be rejected before the model.
What happened / what I found difficult or checked: The first run crashed: a one-character question `x` retrieved six unrelated chunks and reached the model, because retrieval always returns the best six. The SQL-looking and prompt-injection strings contain real words and also reach it. On saved answers, every cited page (and, for 87 checkable claims, every quote) lay inside what the model was shown, and no trap was answered with quotes. In the live runs the model refused both hostile inputs. The CLI printed no reason for `x` on the first real run.
What I did next: Added an input gate (fewer than two word tokens: NO_CONTEXT, no model call), updated the recipe and card in the same commit, added a test, made the CLI print the reason, marked the hostile-input cases as warnings that rely on the model's refusal, and wrote docs/HONEST_RUN.md from the real outputs.
What Claude or another person contributed: Claude designed and ran the audit and wrote the report from the saved outputs. I approved the order.
What I understand now / still do not understand: Retrieval has no relevance floor, so any question with real words reaches the model, and the model's refusal is the only defence for those. I do not know how it behaves on many more hostile inputs (I ran 2 live).
Evidence, commit, and next step: scripts/plausibility_audit.py; reports/plausibility_audit.txt; reports/honest_run_terminal.txt; docs/HONEST_RUN.md; src/pinned_docs/agent.py. Next: clear the audit items.

## 2026-12-20 14:50-15:20: Frictional audit items, run logging, README

Date (mark retrospective entries): 2026-12-20, 14:50-15:20 (written as I worked)
What I tried and expected: Run the instructor's audit tool on my project and clear its five P2 next steps. Expected a small fix list.
What happened / what I found difficult or checked: On a fresh clone it saw 125 files and listed: no LICENSE, no Install section in the README, and my log entries not in the course template (only 1 of 17 recognised as labelled; 6 had no commit or link). Run on my working folder it also scanned 6,409 files, because it counted the downloaded docs snapshots; a clean clone is the fair test. My README still stated figures that had gone stale. Only some runner scripts wrote RUN_LOG rows. Then my own fix backfired: once `validate_evalset.py` logged itself, the test suite (which runs it as a subprocess) wrote 8 junk rows into the real RUN_LOG.md containing temp paths with my username. The privacy gate failed on it, which is how I found it.
What I did next: Added a provisional MIT LICENSE (the audit says to confirm with the instructor; not yet done), rebuilt the README around the four required parts with an Install section, rebuilt this log in the course template (original notes kept; the baseline keyword score corrected in the entry above), changed `models.py` to drop any `*_API_KEY` variable by pattern so no code names a key, made every runner script write a RUN_LOG row (with a test that fails if a new one does not), switched logging off under pytest and scrubbed the repo path and home directory from logged commands, removed the 8 junk rows, and backfilled RUN_LOG rows for earlier runs, marked retrospective.
What Claude or another person contributed: Claude did the edits and ran the audit. I decided the order, did not answer the licence or email questions, and so those defaults are Claude's and provisional.
What I understand now / still do not understand: The audit measures traceability, not quality. I still do not know which licence the course expects, or whether to keep my university email as the commit author (it is on every commit).
Evidence, commit, and next step: LICENSE; README.md; FRICTIONAL.md; RUN_LOG.md; src/pinned_docs/runlog.py; tests/test_runlog_and_pair.py. Next: re-run the audit and the gate, then stop before the repo and PR step.

## 2026-12-20 afternoon: making it library-agnostic, part 1: onboarding any library

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You said you wanted it genuinely library-agnostic and had ample time. I built `pinned-docs add owner/repo` (finds the latest stable tag and the docs folder, fetches only that folder, checks it is big enough, registers it, and refuses with a reason otherwise). I wrote 17 predictions with confidences before running it on libraries I had not touched, and expected most to register with sensible docs.
What happened / what I found difficult or checked: 14 registered, 3 refused (reasonable), and 13 of 17 predictions held. But "registered" was not "right": reading the results showed svelte at the stale tag `v3.59.2` (current is `svelte@5.63.0`) and axum at `v0.4.0` (current `axum-v0.8.9`); 102 of axios's 142 pages were es/fr/zh translations; and spring-boot was refused for a misleading reason. While fixing axios, a "descend into the dominant folder" rule at 80% dropped two of its three sections.
What I did next: Kept the first run unmodified and committed (cf1a8ef), then fixed tag choice (highest version across plain and repo-name-prefixed tags), translation folders, the refusal reason and the descent threshold (90%), each with a test built from a throwaway git repo (22 tests). Appended the outcomes to PREDICTIONS.md without changing the predictions.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code, the predictions and the outcome marks. I set the goal (library-agnostic) and said to go ahead. The predictions are Claude's, not mine; the file says so.
What I understand now / still do not understand: A success count does not show correctness; reading results is what found the defects. Projects change tag schemes. I do not know how many other layouts would still fool the heuristics: 17 libraries is a small sample.
Evidence, commit, and next step: 8930db2, cf1a8ef, 2891f3e; src/pinned_docs/onboard.py; tests/test_onboard.py; reports/onboarding_results_first_run.md; reports/onboarding_rerun.txt; PREDICTIONS.md. Next: version detection.

## 2026-12-20 afternoon: making it library-agnostic, part 2: version detection

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: Read the project's own dependency files to find which version of a library it uses, compare with the pinned docs, and stop the question on a real mismatch. Expected the main risk to be range specifiers.
What happened / what I found difficult or checked: My own tests found two bugs: a Go module is named by its full path (`github.com/spf13/cobra`), so lookup by "cobra" failed; and a library listed with no version (`requests`) was reported as not listed. Running the gate for real on a project with `pydantic==2.0.1` stopped the model call and printed the fix command. Following it registered `pydantic@2.0.1` and the next question reported MATCH, but the agent then wrongly refused a question whose answer is in those docs (the table row ranked 12th, behind blog posts).
What I did next: Fixed both bugs with tests (14), added `VERSION_MISMATCH` as a status, and updated the recipe and card in the same commit. The wrong refusal became the motivation for measuring retrieval across many libraries.
What Claude or another person contributed: Claude wrote the code and tests; I approved the plan.
What I understand now / still do not understand: A declared range cannot reveal the installed version, and lockfile formats I do not read (yarn, pnpm, Maven, Gradle) are invisible. A closed loop that works end to end can still return a wrong answer.
Evidence, commit, and next step: 2891f3e; src/pinned_docs/versions.py; tests/test_versions.py; output shown in docs/LIBRARY_AGNOSTIC.md section 3. Next: measure retrieval at scale.

## 2026-12-20 afternoon: making it library-agnostic, part 3: retrieval at scale

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: Measure retrieval on 39 libraries without a model in the loop: Claude writes a question from a sampled passage and copies the answering sentence, a script verifies it, and the benchmark checks whether the source passage is in the top results. I declared a tuning/held-out split by hash rule first, tried 7 retrieval changes on the tuning libraries, and committed an adoption rule requiring the held-out libraries to agree. I expected some variant to help.
What happened / what I found difficult or checked: Baseline: 0.85 in the top 6, 0.662 on harder questions, 0.855 on held-out; indexing is fast. My "generation finished" watcher fired immediately because a summary file already existed from my small test run, and I committed a partial question set; I noticed because the summary listed 1 library, waited for the process to really end, and re-committed (d6ba650). My benchmark also silently dropped questions whose key sentence was split across a chunk boundary, so variants were scored on different questions; I made unresolved keys count as misses and re-selected. The chosen variant scored 0.865 vs 0.848 on tuning (20 newly found, 13 lost; p = 0.30) and 0.830 vs 0.855 on held-out.
What I did next: By my own rule I kept the baseline. Added `ask --k N` and left the default at 6 because the effect of showing more passages on answers is untested. Documented that about 1 question in 7 misses at 6.
What Claude or another person contributed: Claude designed and ran the benchmark and wrote the rule; I said to go ahead. The questions were written by `claude -p`, which the docs label as model-written.
What I understand now / still do not understand: A +2 point gain on 338 questions can be noise, and a held-out set is what showed it. I do not know how model-written questions differ from real users' questions; I only report the vocabulary-overlap split. Whether a larger k improves answers is open.
Evidence, commit, and next step: 108a133, d6ba650, 9c24faf, 336944d; data/benchmark_split.json; data/benchmark_selection.json; reports/retrieval_benchmark_*.md. Next: read real answers on libraries I did not tune on.

## 2026-12-20 afternoon: making it library-agnostic, part 4: end-to-end spot check

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: Run the real agent on 40 questions (8 seeded-random benchmark questions plus 2 hand-written traps on each of django, fastify, mdbook and tornado), committed before any model call, then read every answer against its key sentence. Expected mostly correct answers and some weak quoting.
What happened / what I found difficult or checked: The trap audit caught my own bad trap (fastify "CACHES" appears in its docs as "caches"; replaced). Results: 29 answered, 3 answerable questions refused, 8 of 8 traps refused. By my reading none of the 29 contradicted the docs; 18 were fully supported and 11 had a claim beyond its quote (often a quote cut at a line break). The 3 wrong refusals had key passages ranked 11th, 51st and 8th. The warnings fired on 7 of 11 weak answers and 4 of 18 supported ones.
What I did next: Saved the labels (data/eval/spotcheck_labels.json), added every new figure to the claims ledger so the gate recomputes it, wrote docs/LIBRARY_AGNOSTIC.md, updated the README, the recipe/card pair and the attestation together, and backfilled RUN_LOG for the experiments I had run with logging switched off.
What Claude or another person contributed: Claude read and labelled all 32 answers on my behalf, which I have not independently re-read. I set the goal and approved the plan.
What I understand now / still do not understand: The pipeline works on libraries it was not tuned on, with the same weaknesses as before (weak quoting, retrieval misses). My "weak" standard is strict, and a different reader would count differently; the sample is 32 answers by one labeller.
Evidence, commit, and next step: b158158; scripts/spot_check.py; reports/spot_check/; data/eval/spotcheck_labels.json; docs/LIBRARY_AGNOSTIC.md; data/claims_ledger.json (L01-L14). Next: re-run the audit and gates, then stop before the repo and PR step.

## 2026-12-20 afternoon: auto-onboarding in ask, AsciiDoc, and the autodoc blind spot

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You asked for three things: onboarding inside `ask`, a retry with more passages on refusals, and support for AsciiDoc. I built `ask --lib owner/repo` (onboards first, pins your project's version when it can, never guesses a repo from a bare name), added `.adoc` reading and re-onboarded spring-boot, and expected the AsciiDoc quality to be lower because of includes and attributes.
What happened / what I found difficult or checked: AsciiDoc worked about as well as the other formats (retrieval 14/15 in the top 6; 8 answers read: 5 supported, 3 weak, 2/2 traps refused). Running auto-onboarding live on `pallets/werkzeug` exposed two things. First, my shortcut for "already registered" skipped the version-aware path, so a project on `werkzeug==2.3.8` was blocked by the gate instead of getting its version pinned (fixed). Second, the answer was a refusal, correctly: werkzeug's API reference is `.. autofunction:: secure_filename`, which pulls the description from a source docstring, so the text file contains no description. I measured how common that is: 14 of 41 libraries have such directives on 10%+ of their pages, and my first measurement was wrong (VitePress `::: tip` containers counted as mkdocstrings; axios showed 65%) until I required a dotted path. The benchmark's question sampler skips directive-only paragraphs, so it never asked these questions: it flatters the tool.
What I did next: Added the version-aware fix, a note printed at onboarding when 10%+ of pages are autodoc, `ONBOARD_REFUSED` as a status, and recipe, card and README changes in the same commits. Tests: 10 new for auto-onboarding, 1 for the autodoc pattern.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and labels. You chose the three features and said to go ahead. The AsciiDoc check was not pre-registered (the questions were drawn after I saw the retrieval result); the labels file says so.
What I understand now / still do not understand: Even a library that onboards cleanly can have a reference section that is not in the text. I do not know how many real questions hit it: that needs real user questions, which I do not have.
Evidence, commit, and next step: 1306739, be48ed8; src/pinned_docs/onboard.py; scripts/autodoc_exposure.py; reports/autodoc_exposure.md; data/eval/spotcheck_adoc_labels.json. Next: the retry test.

## 2026-12-20 afternoon: refusal retry with 20 passages, pre-registered

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: Test whether retrying a refusal once with 20 passages recovers wrongly refused questions without answering traps. I committed the rule (adopt only if no refused trap is answered, at least one wrong refusal is recovered, and none of the new answers contradicts the docs) and the 80 fixed questions (64 on 8 libraries not used in any end-to-end test, 16 new traps audited against the docs) before running. I expected about 6 of the 64 to be wrongly refused.
What happened / what I found difficult or checked: Phase 1 matched (8 wrongly refused of 64, all 16 traps refused). Phase 2 was a harness bug: every second pass returned `NO_CONTEXT` because the evaluation built the agent without enabling the retry, so it asked for zero passages. I almost took that as a result. I made a second pass with retry off raise an error, kept phase 1 and the broken file, and re-ran only phase 2. Real result: 6 of the 8 recovered, 0 of 16 traps answered; I read the 6: 3 supported, 3 weak, none contradicting the docs. The rule held, so `--retry-k 20` became the default. Separately, generating spring-boot questions with `--only` overwrote the 39-library summary file; the ledger caught it (L03), I restored it from git and made partial runs write their own file.
What I did next: Set the default, recorded the labels, added ledger entries L16 to L20 so the gate recomputes every figure, wrote docs/LIBRARY_AGNOSTIC.md sections 7 to 10, and updated the README, recipe, card and attestation in the same commits.
What Claude or another person contributed: Claude wrote the harness, ran it and read the 6 answers; you approved the plan. The adoption rule, set and labels are Claude's work on your behalf; you have not re-read the labels.
What I understand now / still do not understand: Pre-registering the rule meant the decision was not mine to bend after the fact. With 16 traps, zero answered still leaves an upper bound of roughly 17% to 19% on the true rate. The retry costs one extra call per refusal, so traps cost two. I do not know the effect on questions that were answered at 6 passages (they are not retried).
Evidence, commit, and next step: be48ed8 (rule and questions, before the run); scripts/retry_eval.py; data/retry_adoption_rule.json; reports/retry_eval_results.json; reports/retry_eval_results_phase1_with_harness_bug.json; data/eval/retry_eval_labels.json. Next: final checks, then stop before the repo and PR step.

## 2026-12-20 afternoon: accepting links (GitHub folders and Read the Docs), and two problems it exposed

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You asked whether giving a link to a library's documentation would work, and I tested it first: a GitHub repo link worked; a docs-website link and a GitHub folder link were refused. You then asked me to add GitHub folder/file links and Read the Docs links. I built `links.py` (the repo, the release and the docs folder from the link; a branch or Read the Docs `latest` means "latest release", `25.1.x` means the newest release in that series; custom-domain websites are refused with a reason), with the Read the Docs API call injectable so 20 tests run offline. I expected the API to be simple.
What happened / what I found difficult or checked: Probing the API failed on a certificate error: this Python cannot verify HTTPS certificates. That revealed that the PyPI lookup used for the code check had been failing silently for every library I onboarded earlier (werkzeug showed "no Python package" although it is on PyPI), because a failed lookup and "not found" were treated the same. I added a small helper that retries through curl (certificate checking stays on) and reports failures as failures. Live results on six links: 4 registered, 2 refused with the right reasons. Then two mistakes of mine: (1) I used `--force` on `attrs` and `black` while testing, which replaced two registered snapshots; I restored both and checked each against its committed content hash. (2) Auto-onboarding dropped the link information before printing, so the decision about which repo and release the link meant was not shown; found by reading the live output of an `ask`, fixed with a test. A third small one: the output called a tag chosen from your link a "monorepo-style tag".
What I did next: Fixed all three, added the ledger entry (L21) so the gate recomputes the live-link counts, and updated the recipe, card, README, coverage page and attestation in the same commits.
What Claude or another person contributed: Claude (Sonnet 5.5, in Claude Code) wrote the code and tests. You decided what to add. The Read the Docs behaviour was checked against the live API, not assumed.
What I understand now / still do not understand: Reading real output found two bugs the tests did not. The libraries registered before the certificate fix have no Python package mapping, so `--run-code` reports `CODE_NOT_RUN` for them; I have not re-mapped them. A Read the Docs link tells me the repository, not whether that repository's docs match the version the site built.
Evidence, commit, and next step: src/pinned_docs/links.py; src/pinned_docs/net.py; tests/test_links.py; reports/link_support_live.txt; docs/LIBRARY_AGNOSTIC.md section 11. Next: final checks and commit; stop before the repo and PR step.

## 2026-12-20 afternoon: running my own test list, and three problems it found

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You asked what you could ask the tool to test it, then asked me to run that list. I ran 18 questions (known answers, wrongly refused ones, traps, weak spots, version gate, links, the code check) in two lanes. I expected most to behave as I described.
What happened / what I found difficult or checked: Most did (traps refused, false premise corrected, version gate stopped, custom-domain link refused, the retry recovered two refusals and an A/B with `--retry-k 0` showed the refusal). Three things went wrong or were hidden: (1) "Show me code that converts a Pydantic model to a dict" was refused even after the retry; the retry's answer failed the quote check, so it was withheld, but the CLI did not say a retry had happened. (2) The code status line never said whether the snippet ran in the sandbox, because an edit I made earlier silently did not apply. (3) The first run of my own instructions was wrong: I said `pallets/jinja` would onboard, but it was already registered. I also predicted a weak-quote case (django replica) that turned out fully supported.
What I did next: Diagnosed (1) with a retrieval check (the `model_dump` chunk ranked 11th, inside the 20 passages: the failure is vocabulary, not rank), made the CLI explain what a retry did, fixed (2) with a helper and a test, wrote docs/LIBRARY_AGNOSTIC.md section 12, and reverted the test registration.
What Claude or another person contributed: Claude ran the tests and wrote the fixes; you asked for the list and the run. I read each output against the docs; I did not re-verify every claim.
What I understand now / still do not understand: The tool is weak where a question's words differ from the docs' words, and the warnings do not catch every unsupported claim. I do not know how often real users phrase questions like the Pydantic one.
Evidence, commit, and next step: docs/LIBRARY_AGNOSTIC.md section 12; src/pinned_docs/cli.py (second_pass_note, code_status_line); tests/test_agent.py; tests/test_coderun.py. Next: commit, then stop before the repo and PR step.

## 2026-12-20 afternoon: the author's own ten questions

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You gave me ten questions of your own, all "was X removed or changed in the latest version?" across pandas, React, NumPy, SQLAlchemy, Pydantic, Next.js, Flask, scikit-learn, Tailwind and PyTorch. I ran them as written, in two lanes, and expected the registered libraries to do well and the unregistered ones to be a gamble.
What happened / what I found difficult or checked: 6 answered, 3 refused, 1 refused at onboarding; by my reading 7 of 10 handled correctly (pandas, NumPy, SQLAlchemy, Pydantic, scikit-learn, Next.js, and the PyTorch trap). Three exposed problems: (1) React: onboarding registered the wrong folder, the React Compiler's internal notes, because the real docs are in another repository. A defect of mine: the heuristic descended into a deeply nested sub-package folder. (2) Flask: the question is about removal, which is changelog territory, and Flask's `docs/changes.rst` only includes `../CHANGES.rst` from outside the docs folder, so the tool cannot see it (Pydantic's `HISTORY.md` is the same; I had met this earlier and dropped `HISTORY.md` as a question source, but had not understood it as a product gap). (3) Tailwind: docs in a separate repository with no release tags: refused correctly. I also noticed the scikit-learn answer put the model's own hedged inference inside a claim.
What I did next: Reverted the test registrations; added a rule that refuses a docs folder more than 3 levels deep (checked that no registered library is affected), with 2 tests; re-ran React (now refused with a reason); saved the raw outputs; wrote docs/LIBRARY_AGNOSTIC.md section 13; added ledger entries L22 and H08. I did NOT build changelog indexing or commit-pinning for docs-only repositories, because both change what gets indexed and need re-evaluation and your decision.
What Claude or another person contributed: Claude ran the questions and wrote the fix; you chose the questions, which were better tests than mine.
What I understand now / still do not understand: Version-change questions depend on the changelog being inside the docs folder; my tests never asked that kind of question, which is why I missed it. I checked the correct answers against my own knowledge of these libraries, not every cited page, so "7 of 10" is a weaker claim than my earlier hand-labelled checks.
Evidence, commit, and next step: reports/user_questions_run.txt; docs/LIBRARY_AGNOSTIC.md section 13; src/pinned_docs/onboard.py (MAX_DOCS_DEPTH); tests/test_onboard.py. Next: your decision on the changelog fix.

## 2026-12-20 afternoon: changelog search and commit pinning (your "do both")

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You approved both features. Changelog search: a separate index of root-level changelog files (24 of 41 registered libraries have one, already on disk), searched only for history-type questions, so the main corpus and its hashes stay unchanged and no earlier measurement is invalidated. Commit pinning: `--ref main` pins a docs-only repository (react.dev, tailwindcss.com) to a branch's current commit and labels it a snapshot at every step. I committed the evaluation set (13 questions with keys that exist only in changelogs, 6 traps) and an adoption rule before running anything, and expected the changelog to help but not to be perfect.
What happened / what I found difficult or checked: Commit pinning worked first time on your two unanswered questions (React and Tailwind), 9 tests pass, and the version gate refuses to compare a commit with a version. The changelog test: changelog OFF answered 4 of 13, ON answered 9, no trap answered, but 2 of the 9 were wrong, so condition (c) of my rule failed. One was an overclaim ("the only mention is 3.1.3" when the changelog has an earlier entry), a regression from a refusal; the other came from the detector never triggering the changelog search for a question phrased "still emit". Five refusals had shown zero changelog passages because my detector missed "what happened to", "since HTTPX 0.28" and similar. Also: my first attempt to update the recipe and card half-applied because one edit pair was a pointless no-op that failed; I caught it with the drift check.
What I did next: Held to my rule and shipped the changelog search as opt-in (`--history`), not default; widened the detector and re-ran only the 5 misses as an exploratory, labelled-as-post-hoc check (all 5 answered correctly, 4 fully supported); saved my labels; recorded everything in docs/LIBRARY_AGNOSTIC.md sections 14 and 15, the ledger (L23 to L25), the attestation and the README; reverted the test registrations. Your Flask question 7 now answers with `--history` (removed in 2.3.0).
What Claude or another person contributed: Claude wrote the code, tests, rule and labels; you asked for both features. The rule was written before the run, which is why I did not simply switch the feature on.
What I understand now / still do not understand: A feature can look clearly better (9 vs 4) and still fail the safety condition, which is the reason to write the condition first. The version in a changelog claim usually lives in a section title, not in a quote, so those claims will keep drawing warnings. Whether the widened detector is good enough to be the default needs a new pre-registered test on fresh questions; the 5 post-hoc fixes are not that test.
Evidence, commit, and next step: 37b7801 (rule and set, before the run); scripts/history_eval.py; data/history_adoption_rule.json; data/eval/history_eval_labels.json; reports/history_eval.md; reports/commit_pin_live.txt; tests/test_ref_pin.py. Next: final checks and commit, then stop before the repo and PR step.

## 2026-12-20 afternoon: the author's second ten questions

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: You sent a second set of ten questions. I ran them as written with the defaults, using two lanes, and used `tensorflow/docs --ref HEAD` for TensorFlow because its guides are not in the main repository. I expected the well-documented libraries to do well and TensorFlow to be hard.
What happened / what I found difficult or checked: 7 answered, 2 refused, 1 refused at onboarding; by my reading 5 correct (distutils, Redux, Boto3, Zod, and the FastAPI rate-limit trap), 3 partly answered, 2 not answerable. Three gaps: (1) FastAPI's JWT question got the right steps but no code, because 92 of 159 pages pull their code from `docs_src/` with `{* ../../docs_src/... *}` directives, outside the docs folder, so the tool never sees the examples. (2) SQLAlchemy's async-transaction question was refused because "asynchronous" does not match the docs' "async"/"asyncio" (the right chunks ranked 3,139th). (3) Requests and PyTorch answered only part of a multi-part question (no timeout; no training loop or gradient accumulation) and nothing in the output said which parts were missing. TensorFlow was refused because its guides are mostly notebooks.
What I did next: Saved the raw outputs, reverted the test registrations (cpython, redux, boto3, zod, pytorch), documented the results and gaps in docs/LIBRARY_AGNOSTIC.md section 16, and added ledger entries L26 and H11. I did not change code: each gap needs a design decision and a pre-registered test.
What Claude or another person contributed: Claude ran and read the answers; you chose the questions, which again found gaps my own tests had not.
What I understand now / still do not understand: Answering the question as asked often means more than finding one passage: it needs the code, the right vocabulary and a statement of what is missing. A refusal is honest; a silently incomplete answer is less so. I checked facts against my own knowledge, so "5 correct" is weaker than my hand-labelled checks.
Evidence, commit, and next step: reports/user_questions_run_2.txt; docs/LIBRARY_AGNOSTIC.md section 16; data/claims_ledger.json (L26, H11). Next: your decision on which gap to close.

## 2026-12-20 afternoon: reading Jupyter notebooks (the TensorFlow question)

Date (mark retrospective entries): 2026-12-20, afternoon (written as I worked)
What I tried and expected: Your TensorFlow `tf.contrib` question had been refused at onboarding because the guides are notebooks. You said notebooks must be read. I wrote a converter (markdown cells as written, code cells as fenced code, outputs ignored), enabled `.ipynb` in onboarding, and kept it opt-in per library so no existing library's text or hash changes (only pandas has one notebook in its docs; it is unaffected). I expected the conversion to be the easy part and the corpus size (TensorFlow's guides are big) to be the risk.
What happened / what I found difficult or checked: Two old tests asserted that notebooks are refused; they failed as intended and I replaced them with tests of the new behaviour, including a fidelity test against the raw JSON. One edit of mine half-applied (a docstring I had already changed elsewhere), caught when the old tests did not behave as expected. Live: `tensorflow/docs --ref HEAD` onboarded 285 pages (185 notebooks plus markdown), pinned to a commit, and the question was answered correctly, with one quote from a notebook. An audit against the raw JSON of all 185 real notebooks found 0 missing source lines (48,906 checked) and no output text leaked.
What I did next: Updated the recipe, card, README, attestation and the coverage page (including two statements that had gone stale: the scope line and the TensorFlow "format not supported" note), added ledger entries L27 and L28, and reverted the test registration.
What Claude or another person contributed: Claude wrote the converter, tests and audit; you identified the gap.
What I understand now / still do not understand: "Verbatim" for a notebook means verbatim against the cell text, not the JSON bytes; that is honest only if stated, so it is in the attestation. Dropping outputs loses anything a tutorial shows only by running it. The answer did not give a removal version, because the docs say "sunsetted in TF2", not a number.
Evidence, commit, and next step: src/pinned_docs/snapshot.py (ipynb_to_text); tests/test_notebooks.py; scripts/notebook_audit.py; reports/notebook_audit.json; reports/notebook_live.txt; docs/LIBRARY_AGNOSTIC.md section 17. Next: the remaining gaps (code includes, vocabulary, partial answers) when you decide.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Fix "partial answers" (the Requests answer with no timeout, the PyTorch one with no training loop): make the model list the parts of a question the excerpts do not answer. I expected it to name the invented part in a mixed question and stay quiet otherwise.
What happened / what I found difficult or checked: Pre-registered rule, 36 questions. It named the invented part 12 of 12 and answered 0 of 6 traps, but listed gaps on 6 of 8 both-covered questions and 5 of 10 single-part ones (allowed 2 each). Reading them: some were true about the retrieved excerpts (only blueprint passages came back for "blueprint and session") and wrong about the docs; some asked for more than the question did; one was noise ("a working Python code example" for a Rails command). The model-free sentence heuristic flagged 1 of 12 mixed questions.
What I did next: Kept `--coverage` opt-in per my rule, documented it in the recipe, card (FM10), README, attestation and section 18, added ledger entries L29-L32, reverted nothing (no registration was touched).
What Claude or another person contributed: Claude wrote the code, the questions, the rule and the reading of the false alarms; you chose the gap to fix first.
What I understand now / still do not understand: "Not in the excerpts" and "not in the docs" are different statements and one flag cannot make both. I do not know whether subtle gaps (a missing timeout in a code sample) are caught: the test used blatant invented names.
Evidence, commit, and next step: src/pinned_docs/coverage.py; scripts/coverage_eval.py; data/coverage_adoption_rule.json; reports/coverage_eval_scores.json; docs/LIBRARY_AGNOSTIC.md section 18. Next: a prompt that separates "excerpts lack it" from "asked for more", or retrieval per question part.

Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Fix the vocabulary gap (async/asynchronous) with prefix matching in the search. I expected a gain on abbreviation questions.
What happened / what I found difficult or checked: Real gain on the tuning libraries (low-overlap hit@6 0.66 to 0.76), none on held-out (144 of 171 both ways), and on the automatically abbreviated questions 24 of 29 with and without it. The pre-registered condition (c) failed, so it is not adopted. The baseline already coped with abbreviations; the real remaining gap is synonyms, which prefixes cannot fix.
What I did next: Left `prefix_min` in the code, off and not exposed on the CLI; wrote section 19, ledger L33-L35 and `scripts/prefix_verdict.py`. Removed a sentence I had written about your SQLAlchemy question because I had not tested it.
What Claude or another person contributed: Claude wrote the code, the rule and the perturbation set; you chose to attempt the fix.
What I understand now / still do not understand: A tuning-set gain that vanishes on held-out libraries happened twice (stemming, prefixes); I should expect that of any search tweak tuned on the same libraries. Not understood: how to bridge real synonyms without a model.
Evidence, commit, and next step: src/pinned_docs/retrieval.py (prefix_min); scripts/retrieval_benchmark.py --perturb; data/prefix_adoption_rule.json; reports/prefix_verdict.json. Next: #2 (code files outside the docs folder).


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Make FastAPI-style code examples (included from `docs_src/`, outside the docs folder) searchable so answers include code. I expected a clear gain.
What happened / what I found difficult or checked: The first live test (JWT login) refused: generic words in the question pulled the wrong example files and the JWT file ranked 32nd. Indexing each file with its including page's heading and nearby text lifted tuning retrieval from 3 to 6 of 11, but on the pre-registered test half only 5 of 13 questions had a right file in the top 3 (rule: 8). End to end it still helped: 6 answers carrying the key against 2 without, 0 of 6 traps answered, no rejections. A trap term I picked (`teleport`) was in FastAPI's docs; the build check caught it.
What I did next: Kept `--examples` opt-in per my rule; documented in recipe, card, README, attestation, section 20; ledger L36-L40; `examples` registered for FastAPI.
What Claude or another person contributed: Claude wrote the code, questions, rule and the reading of the misses; you asked for it.
What I understand now / still do not understand: Retrieval, not the model, is the bottleneck: when the right file is in the passages the model uses it. Not understood: why the JWT question still ranks its file 8th; a long question full of generic words ("build", "working code") dilutes a word-matching search.
Evidence, commit, and next step: src/pinned_docs/snapshot.py (included_dirs, load_examples, include_context); scripts/examples_eval.py; data/examples_adoption_rule.json; reports/examples_scores.json. Next: #4 (per-part retrieval), which also targets long, multi-part questions.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Two more of the improvements you chose: (#4) retrieve per part of a multi-part question, and (#5) re-test changelog search on fresh questions to see if it can be the default. I expected #4 to fix most of the coverage false alarms and #5 to repeat the earlier mixed result.
What happened / what I found difficult or checked: #4: retrieval got both keys for 11 of 16 against 9 (rule needed +3, failed), answers had both keys for 8 against 5 (passed), the invented-part test stayed 12 of 12; but the coverage list still fired on 12 of 16 documented questions, so false alarms were never mainly retrieval. #5: 12 of 12 answered with the changelog against 1 without, 0 of 6 traps, none wrong by my reading, so by the rule I committed it is now default. In reading the answers I found that four went beyond my key sentence and were right (a later changelog entry confirmed removal).
What I did next: #4 stays opt-in (`--per-part`); #5 default on with `--no-history`; updated recipe, card, README, attestation and sections 21-22; ledger L41-L48; made the history eval's report paths parametrised so the first test's reports were not overwritten.
What Claude or another person contributed: Claude wrote the code, questions, rules and the readings; you chose the items.
What I understand now / still do not understand: The fresh set is easier than the first (I picked self-contained lines), so the jump from 7 of 13 to 12 of 12 is partly my selection; I should not present it as general. I labelled after seeing the answers. Not understood: why the model's not_covered list over-reports on documented questions.
Evidence, commit, and next step: scripts/per_part_eval.py; scripts/history_eval2.py; scripts/history_fresh_score.py; data/per_part_adoption_rule.json; data/history_adoption_rule_fresh.json; reports/per_part_scores.json; reports/history_eval_fresh_scores.json. Next: #8 (onboarding on more libraries).


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Onboard 16 fresh libraries against predictions I committed first, to see whether auto-onboarding generalises (first batch 14 of 17).
What happened / what I found difficult or checked: 12 of 16 correct. The refusals were right every time. The misses that matter are two registrations that look fine and are not: cli/cli (contributor docs, not its manual) and node (`doc` folder, 57% changelogs). A third (compose) is real but only the CLI reference; a fourth (pydantic-settings) was a wrong prediction of mine, the refusal was right.
What I did next: Added content_notes (changelog and contributor shares) to `add`, measured it on all 54 registered folders: it fired on node, and on 12 older libraries for changelog share; it did not fire on cli/cli (39% against a 40% threshold) and I left the threshold alone. Removed the 11 test registrations, registry back to 43.
What Claude or another person contributed: Claude chose the libraries, wrote predictions, code and readings; you chose to run more onboarding tests.
What I understand now / still do not understand: A folder named docs/ is not evidence it is user documentation. I cannot tell from file names alone when a repository's real manual is a website; the honest output is a refusal or a warning, and my warning is a heuristic that already misses the case that motivated it.
Evidence, commit, and next step: data/onboarding_candidates_2.json; data/onboarding_batch2_rule.json; reports/onboarding_results_2.md; data/eval/onboarding_batch2_labels.json; src/pinned_docs/snapshot.py (content_notes); docs/LIBRARY_AGNOSTIC.md section 23. Next: the submission items.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Item #7: give `--run-code` a package mapping for the Python libraries, expecting a 15-minute lookup pass.
What happened / what I found difficult or checked: The coverage was worse than I had told you (2 of 41, not "the ones registered before the certificate fix"). The pass itself verified 30 of 30 against PyPI. Running it live found two real defects the mapping alone did not: a `rel_2_1_10` tag became an invalid pip requirement, and the static guard refused every snippet for requests, httpx, aiohttp and uvicorn because the library under test was on its own deny list. A third, cosmetic: the status line claimed an unexecuted snippet had run.
What I did next: Fixed all three with tests; wrote section 24; added ledger L52 and a gate extractor; updated the README line that said "built for pydantic and flask". Ran two live checks (requests, sqlalchemy), not the other 28.
What Claude or another person contributed: Claude wrote the script, fixes and tests; you asked for it.
What I understand now / still do not understand: I understated the problem to you when I first described it; a mapping count would have shown it. Not checked: whether snippets run correctly for the other libraries, or whether the guard is now too strict or too loose for them.
Evidence, commit, and next step: scripts/remap_pip.py; reports/pip_remap.json; src/pinned_docs/coderun.py; docs/LIBRARY_AGNOSTIC.md section 24. Next: the submission items.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: The blind human check of claim support promised in the pitch. I expected the author and me to agree on most labels and the controls to be caught.
What happened / what I found difficult or checked: 12 of 16 agreed (kappa 0.522), 3 of 4 controls caught, but all four disagreements went the same way: I had called answers fully supported that the author rated lower, and on reading the four against their quotes the author was right on three and defensible on the fourth. The author also rated one blunt control as supported (A03.1), so the ratings carry noise too.
What I did next: Scored with the plan fixed in advance; wrote docs/blind_check/RESULT.md; added ledger L53-L57; marked the README's "18 fully supported" and the attestation as upper bounds; did NOT re-label other answers or invent a corrected figure.
What Claude or another person contributed: Claude built the sheet, the controls, the key and the scoring; the author did the rating (the part only a human could do).
What I understand now / still do not understand: My labelling is lenient in a systematic way (it lets a claim pass when an added parenthetical or "so ..." clause is not in its quote). I do not know how lenient it is across all 35 labelled answers; 16 is a small sample.
Evidence, commit, and next step: scripts/blind_check.py; data/blind_check_plan.json; data/eval/blind_check_responses.txt; reports/blind_check.json; docs/blind_check/RESULT.md. Next: the submission items.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Fold in the author's correction of two blind-check ratings (A03.1 Y->N, A08.3 N->Y), described as typos.
What happened / what I found difficult or checked: The two corrected lines are exactly the two my first report drew attention to (the missed control and one disagreement), so the corrected sheet is not blind for them. Corrected scoring: 13 of 16, kappa 0.636, 4 of 4 controls.
What I did next: Kept the first submission as the headline because it is what the pre-registered plan scored, scored the corrected ratings separately as a sensitivity check, and reported both everywhere; checked line by line that only those two lines differ.
What Claude or another person contributed: the author supplied and corrected the ratings; Claude scored and decided how to report them.
What I understand now / still do not understand: I cannot tell from here whether the first ratings or the corrections were the author's real reading; reporting both is the only honest option. Either way my labels were more generous than the author's, in every disagreement.
Evidence, commit, and next step: data/eval/blind_check_responses.txt (first); data/eval/blind_check_responses_corrected.txt; reports/blind_check_corrected.json; docs/blind_check/RESULT.md. Next: the submission items.

Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: The author's third set of 5 questions (FastAPI JWT with code, Redux createStore, Requests retries, Zod 4 email, FastAPI rate_limit), run as written with default settings (`reports/user_questions_run_3.txt`).
What happened / what I found difficult or checked: Q2 Redux (v5.0.1: `createStore` deprecated, not removed, visual strikethrough only, migrate with `configureStore`, or `legacy_createStore`), Q4 Zod 4 (the method form still works but is deprecated and "will be removed in the next major version", use top-level `z.email()`: I confirmed the removal sentence in the docs, although the claim's quote lacked it and no warning fired), Q5 (no built-in `@app.rate_limit()`: refused, correct) and Q3 Requests (retries via `Retry` + `HTTPAdapter`, timeout, `requests.exceptions.Timeout`, with working-looking code; honest that "exponential" is not described) read as correct. Two claims in Q3 were weakly quoted and the tool warned. Q1 FastAPI JWT returned the right steps (PyJWT-style token, Argon2 hashing with pwdlib, expiry, `OAuth2PasswordBearer`) but **no code**, which the question asked for. Repeating it with `--examples` retrieved the right file (`docs_src/security/tutorial004.py`, in the top 3) but the model still produced no code and cited no example file.
What I did next: Saved the output; reverted the two test registrations (registry back to 43). Did not change the tool.
What Claude or another person contributed: the author wrote the questions; Claude ran them and read the answers against what it knows of these libraries, not every cited page.
What I understand now / still do not understand: Retrieval of the example file worked here (it had ranked 8th before); the missing step is the model turning an included file into a code field, and I have not tried to fix it. The question's long "provide a working code example" wording may also matter; I did not test that.
Evidence, commit, and next step: reports/user_questions_run_3.txt; output/runs. Next: the submission items.


Date (mark retrospective entries): 2026-12-20 (retrospective: original notes written at the time, these rows added later)
What I tried and expected: Compute a precision and recall for the tool's advisory warning against the author's blind ratings (the only human ground truth I have), with the definitions fixed first. I expected recall near the 50% I had reported from my own labels.
What happened / what I found difficult or checked: On 37 claims, precision 7/10 and recall 7/17 with the first ratings (7/16 with the corrected ones): the warning is usually right when it fires but misses more than half of the not-fully-backed claims, a little worse than my own-label figure.
What I did next: Added scripts/warning_pr.py, reports/warning_pr.json, ledger L61-L63, a section in docs/blind_check/RESULT.md and a sentence in the README; did not change the warning rules.
What Claude or another person contributed: the author supplied the ratings that make this possible; Claude wrote the script and the reading.
What I understand now / still do not understand: A small, non-random sample from one rater gives a rough figure only. Whether a better warning is possible (for example one that checks every named identifier and number against its quote) is untested.
Evidence, commit, and next step: scripts/warning_pr.py; reports/warning_pr.json. Next: the submission items.
