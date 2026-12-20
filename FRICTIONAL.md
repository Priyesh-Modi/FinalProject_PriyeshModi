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

## 2026-12-20: remaining 26 eval questions + 25-library benchmark finished
- **25 libraries x 2 seeds (reports/all_libraries.md):** 0 rejected controls and 0 missed mutants in all 50 runs. All 25 are Python-ecosystem docs (md/mdx/rst/txt). Reminder: near-tautological for text not on the page; it does not test answers.
- **Eval, all 31 Pydantic questions (agent / plain-model baseline), keyword score:** agent 29/31, baseline 31/31. **After reading the answers:** agent 29/31 stands; baseline is 30/31.
  - **Baseline A18 was wrong but scored PASS.** The docs map `pydantic.utils.to_camel` to `alias_generators.to_pascal`; the baseline said `to_camel` (and only mentioned `to_pascal` in a side note, which satisfied my keyword). A confident wrong answer with no quote to check it against. This is the case the agent exists for; the agent got A18 right with the table row as its quote.
  - Baseline hand-check covered the opening ~260 chars of each answer, not every sentence, and it relied on me knowing the migration guide. Several baseline answers said they were going from memory.
- **Agent failures (both safe, both mine to fix):**
  - **A19 (wrong refusal).** The chunk with `pydantic.Required` (the "Removed" bullet list) ranks 177th for the question; BM25 cannot connect "still available" to a list of removed names. The model refused correctly given what it saw. A refusal is not verified, so a retrieval miss looks like honesty.
  - **A21 (REJECTED).** Attempt 1: quote `bump-pydantic my_package` is 2 words, under my 4-word minimum. Attempt 2: the reply held two JSON objects and my parser cannot read that. Both are my tool's limits, not a wrong answer.
- **The 4-word minimum is wrong in both directions:** it let `| dict() | model_dump() |` through (pipes count as words) and rejected a legitimate short command. My own gold quote for A21 (`pip install bump-pydantic`, 3 words) breaks the rule. Not changed yet; needs a decision.
- **Honest headline so far:** on 31 questions a plain model is about as accurate as the agent (30 vs 29). I have no evidence the agent is more accurate. What it adds is checkability (quoted source, rejection of unverifiable answers) and one case where the baseline was confidently wrong. n=31, written by me, one library: a signal, not a rate.
- **Unchecked:** whether each agent claim is supported by its quote (A14 and A09 showed it can fail). I read the claims on the questions above, not all 31.

## 2026-12-20: step 1 of 2 — quote rule
- **Changed:** minimum is now 20 characters and 3 alphanumeric tokens (punctuation no longer counts), replacing "4 words". A table-row quote (starts with `|`) needs 2 tokens, and the checker finds the table's header row itself and returns it as `context`; no header (row-like line outside a table) = `TABLE_NO_HEADER`, rejected. The CLI prints the header under the quote. Real check: the A01 row now returns `| Pydantic V1 | Pydantic V2 |`.
- Also: the parser takes the first JSON object in a reply (A21's second failure was a reply with two objects).
- 43 tests pass. Mutation check on Pydantic after the change: 300/300 controls and 1614/1614 mutants on seeds 7 and 99.
- **Side effect, not resolved:** A19's real evidence is the bullet `* pydantic.Required` (2 tokens), which the new rule rejects. Its context is the heading "Removed in Pydantic V2", which the checker does not look up for bullets the way it does for tables. So A19 cannot get a verified answer right now. Options: treat list items like table rows (code finds the nearest heading), or leave it as a known limit.
- The prompt text changed (contract rule 4), so earlier eval results were produced under the old rule and prompt. They are not comparable to reruns without saying so.

## 2026-12-20: step 2 of 2 — retrieval
- **Model-free metric** (`scripts/retrieval_check.py`): is the chunk holding the gold quote in the top 6? Before: **19/21** (misses A04 rank 9, A19 rank 177). After identifier boost + chunk-size cap: **20/21** (A04 fixed; A19 rank 7, still a miss by one place).
- **Identifier boost:** a name in the question (`pydantic.Required`, `model_dump`, `dict()`) adds +6 per exact, case-sensitive occurrence in a chunk (max 2). **Chunk cap:** the real cause of A19's rank 177 was a 414-word "Removed" bullet list with no blank lines becoming one chunk that BM25 length-normalised into oblivion; blocks over 160 words now split at line breaks. Alone, the cap changed nothing (19/21); with the boost, A19 went 177 → 7.
- **Not tuned further.** I did not raise k or the boost to make A19 pass: both are chosen after seeing these 21 questions, so any gain is already partly fitted. These 31 questions are now a development set; claims about the agent will use new held-out questions.
- A19 would also still fail the quote rule (single-bullet evidence, see step 1), so it stays a documented limit.

## 2026-12-20: step 3 — held-out eval set (committed BEFORE any model ran on it)
- **HISTORY.md dropped as a question source.** The pitch said to take questions from it, but the agent's corpus is `docs/` and `HISTORY.md` sits at the repo root, outside it. A question whose answer is not in the corpus is a trap, not a real question. Held-out questions come from `docs/concepts/` pages the dev set never used (performance, strict_mode, type_adapter, unions, config, serialization). To use HISTORY.md I would have to add it to the snapshot, which changes the content hash.
- 23 questions (17 answerable, 6 trap) in `data/eval/pydantic_v2.14.1_heldout.jsonl`; audit: 0 violations. Written by me; same single author and single library as the dev set.
- The dev set (31) stays as a regression set; headline numbers will come from this set, run once.

## 2026-12-20: held-out run (23 questions: 17 answerable, 6 trap; run once, after the step 1-2 changes)
- **Keyword score:** agent 23/23, baseline 19/23. **After reading the answers:**
  - The 4 baseline "fails" were scorer misses, not wrong answers: H07 said "better performance" (my keyword wanted "efficient"/"faster"); HT03, HT05, HT06 correctly said the thing does not exist / was not removed, in phrasing my decline heuristic missed. Hand-judged baseline: 23/23 (I read the first ~300 characters of each answer, so a late error would be missed). Several baseline answers said they were answering from memory.
  - Hand-judged agent: 22/23 correct and 1 partial (H08 explained strict mode but did not say how to turn it on, though the docs show `strict=True`; keyword "strict" passed it).
  - **Verification gap, now measured by reading:** in 4 of the 17 answerable replies a claim went beyond its quote, though every quote was verbatim and the status was VERIFIED. H05: the `str | int` example is not in the quote. H11: "if defer_build is set to True" is not in the quote. H14: the quote is a printed code output line that does not state the principle the claim gives. H15: the quote is an output dict that does not state the override rule. This is my judgement from reading, not a script result.
- **Headline across both sets (hand-judged):** agent 29/31 dev + 22/23 held-out; plain model 30/31 + 23/23. The plain model was at least as accurate in this eval. I have no evidence the agent is more accurate. What it adds is a quoted source for each claim, plus rejection of fabricated quotes (a fabricated quote never reached the output in these runs); the cost is that VERIFIED means "quote exists on the page", not "claim is supported".
- Dev set results came from the older quote rule and prompt; the held-out run used the new ones. Not directly comparable.
- Idea not yet built, model-free: flag claims whose code-like identifiers (backticked names, `snake_case`, numbers) do not appear in their own quote. Would catch H05 and H11 on reading; needs testing on saved runs for false flags before it is trusted.

## 2026-12-20: claim-vs-quote check (`src/pinned_docs/anchors.py`)
- **What it does:** model-free. (1) *Anchor check:* names a claim uses (backticked, snake_case, dotted, CamelCase, `call()`, x.y versions) must have their words in the claim's own quote. (2) *Truncation check:* a quote ending on a word a sentence cannot end on (the, of, into...) or on `,`/`:` was cut mid-sentence. Both are **warnings only**; they do not change pass/fail yet.
- **Measured on all 85 claims in 54 saved VERIFIED agent answers** (dev + held-out). Anchor check flagged 27; truncation check flagged 14. I read every flagged claim and labelled it (`data/eval/anchor_labels.json`):
  - Anchor flags: 8 unsupported (claim adds content the quote lacks), 7 truncated quotes, 10 subject-elided (quote does not name its subject but is about it in context: claim fine, evidence weak), 2 false flags. Two further false flags were my own bug (`e.g` read as a dotted name); fixed.
  - Truncation flags: 11 of 14 mattered (quote cut before the object the claim states); 3 harmless (claim fully inside the quote).
  - **19 of 85 claims (22%) had a real evidence problem** by my reading; both checks together flag all 19.
- **Read these numbers carefully.** (a) The 19 were found by reading what the checks flagged, so "flags all 19" is circular and says nothing about claims the checks passed. I did not read all 58 unflagged claims. (b) One claim I judged bad before the check existed, H15 c2 (quote is an output dict that does not state the override rule), is **not** caught by either check. So recall is not 100%; it is unmeasured, with at least one known miss. (c) The check cannot say a quote supports a claim, only that it contains the names the claim uses. (d) I am the only labeller.
- **Dead end, logged:** I briefly thought quotes could start mid-word (H13 c1 looked like `c allows models`). It was my own display slicing (`[-110:]`). Measured: 0 of 85 quotes start or end mid-word.
- **Pattern worth acting on:** the model often stops a quote at a line break, just before the noun the claim depends on. Fixing the prompt (quote whole sentences) is cheaper than rejecting; but any rerun on the dev/held-out sets is now contaminated, because this check was designed after reading their answers. A clean test needs a new set, ideally a second library.
- **Open decision:** keep as warnings, or reject + retry on flags (would raise rejections; 10 of 27 anchor flags are subject-elided and fine in substance).

## 2026-12-20: second-library eval set (Flask 3.1.3), committed before any model ran on it
- **Why:** the anchor/truncation checks were designed after reading the Pydantic dev and held-out answers, so those sets can no longer test them. This set is the clean test, and the first evidence for "works on other libraries" beyond the quote checker's text matching. Flask differs in format (reStructuredText, not Markdown) and style.
- **Set:** `data/eval/flask_3.1.3.jsonl`, 23 questions (17 answerable from config, quickstart, errorhandling, blueprints, testing, appcontext; 6 traps: nonexistent method, nonexistent config x2, other library, nonexistent feature, false premise). Audit: 0 violations. Written by me from the pages, one author again.
- **Frozen before running:** code under `src/` and `scripts/` is not to be changed between this commit and the run; the runner now records the git commit and whether `src`/`scripts` were dirty. Retrieval (model-free) on this set: see `reports/retrieval_flask.txt`.
- **Note on the gold-quote audit:** it checks the key against the docs, not against the checker's own quote rules (e.g. F10's gold is a fragment).

## 2026-12-20: Flask 3.1.3 run (clean test; code commit 4673b27, tree not dirty; run once)
- **Keyword score:** agent 22/23, baseline 19/23. **After reading all answers:** agent 22/23 (F02 wrong refusal), baseline 23/23 (the 4 "fails" F06, FT01, FT04, FT05 were scorer misses; baseline hand-check covered the opening ~330 characters only).
- **F02 (agent):** the `TESTING` config entry is the gold chunk at retrieval rank 8 (model-free metric had predicted this miss: 16/17). The model refused honestly given what it saw. The baseline answered F02 correctly.
- **Plain model has now matched or beaten the agent on all three sets** (dev 30 vs 29 of 31, Pydantic held-out 23 vs 22 of 23, Flask 23 vs 22 of 23, all hand-judged). No accuracy advantage shown. Traps: agent refused 6/6; baseline caught 6/6 in substance.
- **Claim-vs-quote check on a clean set:** 42 claims; 13 warned (labels in `data/eval/anchor_labels_flask.json`): 1 unsupported, 3 truncated quotes, 9 subject-elided (claim fine, evidence weak), 0 false. By reading all 42 I found **8 claims with a real evidence problem (19%)**: the 4 true positives above plus **4 the check missed**: F03 c1 ("secrets module" is not in its quote), F07 c2 ("defaults to False" not in its quote), F08 c3 and F17 c2 (quote cut before "in code"). **Recall on this set: 4 of 8 (50%). Precision for a real problem: 4 of 13 flags (31%)**; the other 9 flags are weak-but-fine evidence. On the Pydantic set these looked better (circular labelling); this is the more honest figure.
- **8 of 16 verified answerable answers (50%) contained at least one claim whose quote does not fully back it.** "VERIFIED" means the quotes exist, not that the claims are supported.
- **Why the misses:** anchors only fire on code-like names; plain-prose claims ("secrets module"), `False`, and quotes cut before a short phrase slip through.
- 4 of 42 claims for context: my reading is one person's judgement, and a stricter or looser reader would count differently.

## 2026-12-20: Option A taken — "VERIFIED" renamed `QUOTES_FOUND`
- **Why:** the Flask run showed that half the answers carrying that label had at least one claim its quote did not fully back, and my warning checks caught half of those problems. A label that sounds like "checked and correct" is the overclaim this course warns about. The status now names what the code actually checks: every quote exists word for word on the cited page.
- **Done:** renamed in `agent.py`, `scoring.py`, CLI, tests, `anchor_eval.py`; the CLI prints the caveat before the claims and counts warned claims; the README opens with a plain statement of what the status does and does not guarantee, including that the plain model matched the agent's accuracy on all three sets. 54 tests pass. Checked the CLI output by replaying a saved Flask answer (no model call).
- **Left as written:** saved eval records (`reports/eval/*`) and earlier dated entries in this log still say VERIFIED, because they are a record of what was said and run at the time. Scoring and `anchor_eval.py` accept both names so old runs still read.
- **Not changed:** the checks themselves. Warnings still do not reject. Option B (stricter prompt and check, tested on a third library) stays open if time allows.

## 2026-12-20: run-the-code check
- **Safety decision:** running model-written code on this machine is a real risk, so it is opt-in (`--run-code`), uses a throwaway venv pinned to the exact version, a temp cwd, a stripped env (no API key), a timeout, and an AST guard. The guard is not a sandbox; a test (`test_KNOWN_GAP_...`) records that dynamic names (`getattr(__builtins__, 'ev'+'al')`) get through. The guard also refuses legitimate doc snippets like `app.run()`.
- **Known-answer tests against real pydantic==2.14.1** (3 pass): new name OK, `.dict()` caught as DeprecationWarning (the pitch's central case), invented method is an error.
- **Saved snippets (33):** first pass reported 26 OK / 6 CODE_ERROR / 1 UNSAFE. Reading the 6 showed none was a wrong API: 3 need pytest/pydantic_settings, 3 use undefined names (doc fragments). `CODE_ERROR` was overstating, so I split it: `CODE_MISSING_DEPENDENCY` (module is not the pinned library) and `CODE_INCOMPLETE` (NameError). A missing module under the library's own name stays `CODE_ERROR`, since that signals a made-up import. After the split: 26 OK, 3 missing dependency, 3 incomplete, 1 unsafe.
- **Real value seen:** H14's snippet ran under 2.14.1 and printed the polymorphic output its claim described: execution backed a claim whose quote did not.
- **Limits:** 3 of the 26 OK snippets assert nothing; only pydantic and flask have pip mappings (others say `CODE_NOT_RUN`, not implemented); a pass is "ran", not "right"; the saved snippets were not designed to fail.

## 2026-12-20: break attempt (full write-up: `docs/BREAK_ATTEMPT.md`)
- **The guard I had just shipped fell to 5 of 5 harmless-canary attacks.** I had written "not a sandbox" in the docs but had not proved it. My first `sandbox-exec` attempt (a folder denylist) failed twice: denying reads under `/Users` broke Python's own path resolution (it needs metadata), and my canary in `/private/tmp` sat outside the denied folder and was still readable. A folder denylist always misses somewhere; an allowlist fixed it. Python then died silently until I allowed reading the directory `/` itself.
- **Attack 5 of 5 was weak** (stripped `HOME` made it list only the temp dir). Said so in the write-up instead of counting it as a block.
- **Could not break the model live** with false premises (5), version mismatch (3) or refusal override (4). The failures I found are in the checking code and are proven deterministically: contradiction with a real quote, and quote laundering through the retry loop.
- **Overlap warning added** after measuring it: 6% of real claims flagged, 98% of random mismatches caught, only 77% of same-page mismatches. Threshold picked on the same data, so optimistic.
- **Own slip:** my first attempt to write this up used a shell command with an unwrapped Python block; it failed to parse and changed nothing. Re-done.
- Not fixed: contradiction (needs semantic judgement), missing version detection, sandbox only on macOS.
