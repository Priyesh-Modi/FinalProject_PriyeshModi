# Pinned Docs, Cited Answers
### A coding assistant that answers from a library's own documentation, and shows its sources

*Case study by Priyesh Modi. Built with Claude Code as a coding assistant: `FRICTIONAL.md` and the README record what the assistant wrote and what I decided.*

**Links:** repository: ______ · pull request: ______ · video: ______

## The problem
Consider a backend developer upgrading a Python service from Pydantic v1 to v2. They ask an AI assistant how to replace `.dict()`. The answer reads well, and it may describe the wrong version, or an API that was never there. Nothing in the answer says where it came from, so the developer cannot check it cheaply. The cost shows up later as a failed build, or worse, as code that runs and quietly does the wrong thing.

## What I built
`pinned-docs` is a command-line tool that answers a question about a library **only from that library's own documentation, pinned to one release**, and prints a verbatim quote for every claim.

```
question -> search the pinned docs (plain code) -> Claude answers from the top passages, one quote per claim
         -> a script checks every quote word for word on its cited page -> answer printed, or refused
```

- It downloads the docs of one exact release (Flask 3.1.3, for example), ranks passages against the question with a classical keyword search, and calls the model once with its tools turned off.
- If any quote cannot be found word for word on the page it cites, the answer is withheld. If the docs are silent, the tool refuses instead of guessing.
- It works on 43 registered libraries and onboards others from a GitHub or Read the Docs link. It can warn when your project's dependency version differs from the pinned docs, run the suggested code in a sandbox on request, and search changelogs for "when was this removed?" questions.
- It ships as an AI-facing recipe plus a human card, with a drift check that fails when either disagrees with the code.

What it looks like, from a real run: asked whether FastAPI has a built-in rate-limit decorator, it refuses.
```
[REFUSED] fastapi 0.168.3
The excerpts do not mention any built-in @app.rate_limit() decorator, the version that introduced one, or how to configure rate limiting in FastAPI.
```

## The measurable improvement
**Wrongly refused questions went from 8 of 64 to 2 of 64, with no trap answered.** When the model refuses, the tool retries once with 20 passages instead of 6. I wrote the adoption rule before running the test. On 80 fresh questions (64 answerable, 16 deliberately unanswerable), answered questions rose from 56 to 62 of 64, and none of the 16 traps was answered. The sample is small and the 16 traps are few. Source: `scripts/retry_eval.py`, `reports/retry_eval.md`, ledger entry L16.

## Verified versus inferred
- **Verified by code:** that each quote exists on the page it cites. I tested this on 25 libraries by deliberately breaking quotes: no broken quote was accepted and no genuine one rejected. That result is close to circular, because the checker is simple.
- **Not verified, and labelled so:** whether a quote *supports* its claim; whether a refusal is correct; everything the model says in its own words.
- **Human-checked:** the answer-quality labels were first written by Claude. I then rated 45 claims blind, from their quotes alone, without seeing those labels. We agreed on 12 of 16 answers (kappa 0.52), and every disagreement showed the AI-written labels to be too generous. I corrected two of my ratings after seeing the first report; the repository reports both versions.

## Failure modes
1. **A real quote under an unsupported claim.** In the spot check on 4 unseen libraries, 11 of 29 answers had a claim stating something its quote does not contain (8 of 16 in the Flask test). Those labels were written by Claude, and the blind check suggests they were lenient, so the true share is probably higher. The tool's warning fired on 7 of those 11 answers and on 4 of the 18 labelled fully supported.
2. **The right passage is not retrieved.** Keyword search misses synonyms (`dict` versus `model_dump`). About 15% of benchmark questions had their key passage outside the top 6, across 39 libraries.
3. **Docs that are not in the docs folder.** FastAPI keeps its example code outside it. An opt-in index finds the right file for 5 of 13 questions, which is why it is not on by default.
4. **Registering the wrong folder.** In a second onboarding batch of 16 libraries, one registered contributor documentation and another a changelog-heavy folder.
5. **Drift** between the recipe, the card and the code, which a script checks on every commit.

## The one limitation it cannot verify
Whether a claim really follows from its quote. A quote can exist on the page and still not mean what the answer says it means. The tool makes the evidence checkable; the reader still has to read it.

## Demo
```bash
git clone <repository> && cd pinned-docs
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'      # Python 3.10+ and git
python3 scripts/fetch_snapshots.py --only fastapi                # downloads the pinned docs (internet)
.venv/bin/pinned-docs ask --lib fastapi "Does FastAPI provide a built-in @app.rate_limit() decorator?"   # needs a logged-in `claude`; refuses, correctly
.venv/bin/pytest -q                                              # 217 tests, no model or network needed
```
The README shows real output for a second question, and the pull request holds the full diff and the checks that were run.

## What I would do next
Measure claim support with a second human rater, and test a model-based check that a claim follows from its quote against my 16 blind-rated answers before trusting it.
