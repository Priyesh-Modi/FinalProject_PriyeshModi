# Pinned Docs, Cited Answers: a coding assistant that shows its sources

*A case study for a technical hiring manager. Built with Claude Code as a coding assistant; the repository's `FRICTIONAL.md` and README say what the assistant wrote and what I decided.*

## The problem
A developer upgrading a library asks an AI assistant how to do something. The answer reads well, and it may describe the wrong version or an API that was never there. The developer has no cheap way to tell: nothing in the answer says where it came from. The cost shows up later as a failed build or, worse, code that runs and quietly does the wrong thing.

## What I built
A command-line tool, `pinned-docs`, that answers a question about a library **only from that library's own documentation, pinned to one release**, and shows a verbatim quote for every claim.

```
question -> search the pinned docs (plain code) -> Claude answers from the top passages, one quote per claim
         -> a script checks every quote word for word on its cited page -> answer printed, or refused
```

- It downloads a library's docs at one exact version (Flask 3.1.3, for example) and ranks passages against the question with a classical keyword search; the model is called once, with tools turned off.
- If any quote cannot be found on its page, the answer is rejected. If the docs are silent, the tool refuses.
- It onboards a new library from a GitHub or Read the Docs link, warns when your project's dependency version differs from the pinned docs, runs the suggested code in a sandbox on request, and searches changelogs for "when was this removed?" questions.
- It is packaged as an AI-facing recipe plus a human card, with a drift check that fails when either one disagrees with the code.

## The measurable improvement
**Wrongly refused questions went from 8 of 64 to 2 of 64, with no trap answered.** When the model refuses, the tool now retries once with 20 passages instead of 6. I wrote the adoption rule before running the test: on 80 fresh questions (64 answerable, 16 deliberately unanswerable), answered questions rose from 56 to 62 of 64, and none of the 16 traps was answered. Source: `scripts/retry_eval.py`, `reports/retry_eval.md`, ledger entry L16. The sample is small and the 16 traps are few.

## Verified versus inferred
- **Verified by code:** each quote exists on the page it cites. Tested on 25 libraries by deliberately breaking quotes: 0 broken quotes accepted, 0 genuine quotes rejected, which is close to circular because the checker is simple.
- **Not verified, and labelled so:** that a quote *supports* its claim; whether a refusal is correct; everything the model says in its own words.
- **Human-checked:** the answer-quality labels were first written by Claude (the AI assistant I built this with). I then rated 45 claims blind from their quotes alone, without seeing those labels. We agreed on 12 of 16 answers (kappa 0.52), and the one-sided result is the finding: the AI-written labels were too generous. I also corrected two of my ratings after seeing the first report; the repository reports both versions.

## Failure modes
1. **A real quote under an unsupported claim.** In the spot check on 4 unseen libraries, 11 of 29 answers had a claim stating something its quote does not contain (8 of 16 in the Flask test); those labels were written by Claude and the blind check suggests they were lenient, so the true share is probably higher. The tool's warning fired on 7 of those 11 and on 4 of the 18 answers labelled fully supported.
2. **The right passage is not retrieved.** Keyword search misses synonyms (`dict` versus `model_dump`); about 15% of benchmark questions had their key passage outside the top 6 of 39 libraries.
3. **Docs that are not in the docs folder.** FastAPI keeps its example code outside it; an opt-in index finds the right file for 5 of 13 questions.
4. **Registering the wrong folder.** A second onboarding batch registered contributor docs for one library and a changelog-heavy folder for another, out of 16 libraries.
5. **Drift** between the recipe, the card and the code, which a script checks on every commit.

## The one limitation it cannot verify
Whether a claim really follows from its quote. A quote can exist on the page and still not mean what the answer says it means. The tool makes the evidence checkable; the reader still has to read it.

## Demo
```bash
git clone <this repository> && cd pinned-docs
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'      # Python 3.10+ and git
python3 scripts/fetch_snapshots.py --only requests               # downloads the pinned docs (internet)
.venv/bin/pinned-docs ask --lib requests "How do I set a timeout on a GET request?"   # needs a logged-in `claude`
.venv/bin/pinned-docs ask --lib fastapi "Does FastAPI provide a built-in @app.rate_limit() decorator?"   # refuses, correctly
```
The README shows the real output of both, and the pull request holds the full diff and the checks that were run. The second command needs its docs fetched the same way (`--only fastapi`).

## What I would do next
Measure claim support with a second human rater, and test a model-based check that a claim follows from its quote against my 16 blind-rated answers before trusting it.
