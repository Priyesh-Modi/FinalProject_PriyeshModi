# Library coverage: what "any library" means here, and the evidence

Every figure below is in the claims ledger (`data/claims_ledger.json`) and is recomputed from its record by `python3 scripts/ethics_gate.py`.

## 1. The claim, scoped
**The tool works on a library whose documentation is text files (`.md`, `.mdx`, `.rst`, `.txt`) in a git repository at a release tag.** For such a library, `pinned-docs add <owner/repo>` finds the latest stable tag and the docs folder, fetches only that folder, checks it is big enough to answer from, and registers it. When it cannot, it **refuses with a reason** and registers nothing.
It does **not** read documentation that is generated from code (rustdoc, Javadoc, typedoc), notebooks, AsciiDoc, or websites. It is not shown to give good answers for "any question": it refuses when the docs are silent, and (section 4) it also refuses sometimes when the docs are *not* silent.

## 2. Onboarding: 17 libraries I had not touched
I wrote down a prediction and a confidence for each before running anything (`PREDICTIONS.md`, committed first), then ran `scripts/onboard_batch.py` (`reports/onboarding_results_first_run.md`).

First run: 17 candidates, 14 registered, 3 refused, 0 errors. Of my 17 predictions, 13 held, 3 did not hold, and 1 held partly. Calibration, descriptive only because 16 yes/no predictions is too few to judge skill: mean confidence 0.76, share that held 0.81, Brier 0.120 (slightly under-confident). The predictions were made by Claude, not by the author. The refusals were all sensible: `expressjs/express` (no docs folder; its docs live in another repository), `pytest-dev/pluggy` (docs too small to answer from), `spring-projects/spring-boot` (AsciiDoc).

**But "registered" was not the same as "right".** Reading the results, I found three defects in my own onboarding, none visible from the success count:
1. **Stale tags, silently.** Svelte's latest tag is `svelte@5.63.0` but it registered `v3.59.2`; axum's is `axum-v0.8.9` but it registered `v0.4.0`. Both projects changed their tag naming over time, and my pattern found the newest tag *of the old scheme*. Fix: take the highest version across plain tags and tags prefixed with the repository's own name, and ignore tags prefixed with another package's name (pydantic's `core-v2.50` is a different package).
2. **Translation pollution.** 102 of axios's 142 "pages" were Spanish, French and Chinese copies, because the filter only recognised translations when an `en` folder existed. Fix: language-code folders are dropped when English docs exist beside them.
3. **A misleading refusal.** spring-boot was refused because of one stray `.md` file; the real reason is that its docs are 217 AsciiDoc files. Fix: the refusal now says so.
A fourth problem surfaced while re-running axios: a "descend into the dominant sub-folder" rule at 80% silently dropped two of its three sections. Raised to 90%. Each fix has a test built from a throwaway git repo with that layout (22 tests in `tests/test_onboard.py`), and the re-run is recorded in `reports/onboarding_rerun.txt`.

## 3. Version detection
`pinned-docs versions <project>` and `pinned-docs ask --lib X --project <project>` read `requirements*.txt`, `pyproject.toml` (PEP 621 and Poetry), `uv.lock`, `poetry.lock`, `Pipfile.lock`, `package.json`, `package-lock.json`, `go.mod`, `Cargo.toml`/`Cargo.lock` and `Gemfile.lock`, prefer a lockfile's resolved version over a pin over a range, and compare with the pinned docs. A different minor or major version (or a declared range that excludes the pinned version) stops the question (`VERSION_MISMATCH`, the model is not called) and prints the `pinned-docs add ... --tag <your version>` command that pins the right docs.
Closed loop, run for real: a project with `pydantic==2.0.1` was stopped; the printed command registered `pydantic@2.0.1` (86 pages); asking again reported `MATCH`.
**Limits.** A range such as `>=2,<3` says only that the pinned version is allowed, not what is installed. Not read: `yarn.lock`, `pnpm-lock.yaml`, `pom.xml`, `build.gradle`, `composer.json`. And that closed-loop run exposed a retrieval failure: against the 2.0.1 docs the agent *refused* a question whose answer is in the docs (the table row ranked 12th, behind blog posts), which is what section 4 measures.

## 4. Retrieval at scale (no model in the loop)
For each of 39 libraries (Python, JavaScript/TypeScript, Go, Rust and Ruby ecosystems), Claude wrote questions from sampled doc passages and copied the sentence that answers each; a script verified the sentence is verbatim, dropped questions that copy the passage's wording, and measured vocabulary overlap: 509 model-written questions kept (`data/eval/auto/`). The benchmark asks whether the chunk holding that sentence is among the top results.
**What this measures:** whether retrieval surfaces the passage a question was written from. **What it does not:** whether the answer is right, or whether real users would ask these questions (the questions are model-written and may share vocabulary with the source; 30% of them have overlap below 0.35, which I report separately).
I declared a tuning/held-out split of the libraries by a hash rule before any question existed (`data/benchmark_split.json`: 26 tuning, 13 held-out).

| Baseline retrieval (`scripts/retrieval_benchmark.py --variant baseline`) | Value |
|---|---|
| Source passage in the top 6, macro average over 39 libraries | 0.85 |
| In the top 10 / the top 20 | 0.896 and 0.937 |
| On the harder low-overlap questions, top 6 | 0.662 |
| 13 held-out libraries, top 6 (26 tuning libraries: 0.848) | 0.855 |
| Largest corpus (django, 5684 chunks) | index build under 1s; slowest query under 20 ms |

So roughly **one question in seven, and one in three of the harder ones, has its source passage outside the 6 the model is shown**, which is how a wrong "the docs don't say" happens. Retrieval speed is not the constraint.

**A variant that did not generalise.** I tried 7 changes (heading-aware chunking, heading text weighting, a down-weight for blog/changelog pages, light stemming, and combinations). Scored on the 26 tuning libraries the best, `headings_prior_stem`, got 0.865 against 0.848, but on the same 338 questions it had 20 newly found and 13 newly lost questions (sign test p = 0.30: indistinguishable from noise). I committed the choice and an adoption rule *before* touching the held-out libraries (`data/benchmark_selection.json`). On the held-out libraries it did **worse**: 0.830 against 0.855, and 0.585 against 0.660 on the harder questions. By my own rule it was not adopted. A first version of this benchmark also silently dropped questions whose key sentence was split across chunks, so variants were scored on different questions; it now counts those as misses.
Showing the model more passages is the one lever that consistently helps (top 10: 0.896; top 20: 0.937); it is exposed as `ask --k N` and left at 6, because its effect on answer quality is untested.

## 5. End to end on four libraries not tuned on
`scripts/spot_check.py`: 8 questions drawn by seeded random from the benchmark questions for each of django, fastify, mdbook and tornado, plus 2 hand-written traps each (an invented API, and a question from another library; the audit caught one trap whose term was actually in the docs). The questions were committed before any model ran.
Results: 40 questions, 29 answered, 3 answerable questions refused, 8 of 8 traps refused. I read every answer against the key sentence (`data/eval/spotcheck_labels.json`, one labeller, not blind). **No answer contradicted the docs.** Of the 32 answerable questions: 18 fully supported (every claim's content is in its own quote), 11 with a claim beyond its quote (correct in substance, but a claim states something its quote lacks, usually because the quote was cut off at a line break), and 3 wrong refusals, where the docs state the answer but retrieval ranked it 11th, 51st and 8th. The warnings fired on 7 of 11 weak answers and on 4 of 18 supported answers.
The key passage was in the top 6 for 27 of 32 questions (84%), in line with the benchmark's 85%.

## 6. What is not shown
- That it works on documentation that is not text in a git repo, or on libraries onboarding refuses.
- Answer *quality* beyond the 4 libraries x 8 questions (plus Pydantic and Flask earlier), all judged by one reader who is not the author.
- Real user questions: every benchmark question is model-written from a passage.
- The code check outside Python (only pydantic and flask have a package mapping).
- That 6 passages is the right number for large documentation sets; about 15% of questions miss at 6.
- Non-English documentation, versioned docs hosted outside the repo, or libraries whose docs changed layout between tags.
