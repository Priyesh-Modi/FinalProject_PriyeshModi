# Library coverage: what "any library" means here, and the evidence

Every figure below is in the claims ledger (`data/claims_ledger.json`) and is recomputed from its record by `python3 scripts/ethics_gate.py`.

## 1. The claim, scoped
**The tool works on a library whose documentation is text files (`.md`, `.mdx`, `.rst`, `.adoc`, `.txt`) in a git repository at a release tag.** For such a library, `pinned-docs add <owner/repo>` finds the latest stable tag and the docs folder, fetches only that folder, checks it is big enough to answer from, and registers it. When it cannot, it **refuses with a reason** and registers nothing.
It does **not** read documentation that is generated from code (rustdoc, Javadoc, typedoc), notebooks, or websites, and it cannot see API descriptions that Sphinx autodoc or mkdocstrings pull from source-code docstrings (section 10). It is not shown to give good answers for "any question": it refuses when the docs are silent, and (section 4) it also refuses sometimes when the docs are *not* silent.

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
- That it works on documentation that is not text in a git repo, or on libraries onboarding refuses; or on API-reference questions for libraries whose reference is generated from docstrings (section 10).
- Answer *quality* beyond the 4 libraries x 8 questions (plus Pydantic and Flask earlier), all judged by one reader who is not the author.
- Real user questions: every benchmark question is model-written from a passage.
- The code check outside Python (only pydantic and flask have a package mapping).
- That 6 passages is the right number for large documentation sets; about 15% of questions miss at 6.
- Non-English documentation, versioned docs hosted outside the repo, or libraries whose docs changed layout between tags.

## 7. `ask` onboards a library by itself
`pinned-docs ask --lib owner/repo "question"` (or a git URL) onboards the library first if it is not registered, prints what it chose (tag, docs folder, file types, page count, and a reminder that the choice is a heuristic), then answers. With `--project DIR` it pins the release your project uses (`werkzeug==2.3.8` registered `werkzeug@2.3.8`, and the version check then reported MATCH); with only a version range, or nothing, it uses the latest release and says which. A bare name such as `django` is **not** guessed into a repository, and `--no-onboard` forbids any download. If onboarding refuses, the status is `ONBOARD_REFUSED`, nothing is registered and the model is not called. Tested offline with throwaway git repositories (10 tests) and live on `pallets/werkzeug`.
Side effects to know: `ask` now downloads from the internet and writes into `data/`. The text it fetches reaches the model only as excerpts whose quotes are checked, so a hostile docs page cannot make the tool state something its quotes do not contain, but it could still steer the wording of an answer.

## 8. AsciiDoc
`.adoc` and `.asciidoc` are now read, so `spring-projects/spring-boot` (refused in the first onboarding run) registers: spring-boot: 191 pages (.adoc); retrieval hit@6 0.933 on 15 questions. This is exploratory (the 8 questions were drawn after I had seen the retrieval result, not pre-registered): of 8 answers, 5 supported, 3 weak, 0 wrong refusals, and both traps refused. AsciiDoc macros (`javadoc:...[]`, `xref:`) appear inside quotes verbatim, which is acceptable but noisy.

## 9. Retrying a refusal with more passages (pre-registered, then adopted)
**Rule, committed before the run** (`data/retry_adoption_rule.json`): adopt a retry with 20 passages as the default only if (a) no trap refused at 6 passages is answered on the retry, (b) at least one wrongly refused question is answered, and (c) by my reading no newly answered question contradicts its key. I drew a fresh batch (8 questions on each of 8 libraries not used in any earlier end-to-end test = 64, plus 16 new traps) and committed it first.
**A harness bug first:** my first phase 2 reported `NO_CONTEXT` for every refusal because the evaluation built the agent without enabling the retry, so the "second pass" asked for zero passages. That was not a result. I fixed the harness, made a second pass with retry off raise an error instead of returning nothing, kept phase 1 as it was, and re-ran only phase 2 (`reports/retry_eval_results_phase1_with_harness_bug.json` keeps the broken one).
**Result:** 80 questions. At 6 passages 56 of 64 answerable questions were answered and 8 refused; all 16 traps refused. On the second pass the model answered 6 of the 8 wrongly refused questions (still refused: 2) and **answered none of the 16 traps**. I read the 6: 3 fully supported, 3 weak, and none contradicts the docs. All three conditions held, so `--retry-k 20` is now the default for `ask` (`--retry-k 0` turns it off): 62 of 64 answerable questions answered instead of 56.
**Limits:** 64 questions on 8 libraries, model-written, labelled by one reader; with only 16 traps, "0 answered" does not rule out an occasional trap being answered (the upper bound on the rate is roughly 17% to 19%). It costs one extra model call per refusal, and every trap refuses, so a trap question costs two calls. The earlier evaluation numbers in this repo were produced without the retry.

## 10. The API-reference blind spot
Sphinx `autodoc`/`autosummary` and mkdocstrings write the reference as a directive (`.. autofunction:: secure_filename`) and fill in the description from source-code docstrings when the site is built. The text file holds only the directive, so the tool cannot see the description: asked what `secure_filename` does, it refused, correctly given what it was shown (werkzeug, live). `scripts/autodoc_exposure.py` measures how common this is: 14 of 41 libraries have autodoc directives on 10%+ of their pages (celery 62%, rich 57%, werkzeug 47%, pydantic 37%, sqlalchemy 31%; `reports/autodoc_exposure.md`). `pinned-docs add` now warns when it sees 10% or more.
**This also means the 39-library retrieval benchmark flatters the tool:** its question sampler skips directive-only paragraphs, so it does not ask the API-reference questions this gap affects. For such questions the library's own site is the better source.

## 11. Links
`add` and `ask --lib` accept more than `owner/repo` (`src/pinned_docs/links.py`):
- **GitHub folder or file links** (`github.com/o/r/tree/<ref>/docs`, `.../blob/<ref>/docs/page.rst`): the repository, and the docs folder from the link (a file link uses its folder). A ref that is a release tag pins that release; a branch such as `main` is not a release, so the latest release tag is used and the output says so. Branch names containing slashes (`release/3.x`) are matched whole; a ref that is neither a tag nor a branch is refused, not guessed.
- **Read the Docs links** (`<project>.readthedocs.io/en/<version>/`, `readthedocs.org/projects/<project>/`): one lookup in the Read the Docs API for the project's source repository, then the version in the link selects the release: `25.1.0` that release, `25.1.x` the newest release in that series, `stable`/`latest` the latest release tag (they are not fixed releases).
- **Anything else** (a documentation website, a custom domain such as `docs.celeryq.dev`): refused with a reason and a pointer to give the repo, a folder link or a Read the Docs link. A website has no release tags, can change under the quotes, and may not be your version.
Live check of six links (`reports/link_support_live.txt`): 4 registered and 2 refused. The GitHub folder link (`cattrs/tree/main/docs`) took the docs folder from the link and the latest release; `attrs.readthedocs.io/en/25.1.0/` and `/en/25.1.x/` both pinned 25.1.0; `black.readthedocs.io/en/stable/` used the latest release; the custom-domain site and a made-up Read the Docs project were refused with their reasons. 20 offline tests cover the parsing and the failures. Passing a Read the Docs link to `ask` took it all the way to a quoted answer.
**Two things this exposed in my own earlier work:**
1. **The PyPI lookup had been failing silently on this machine** (the Python here cannot verify HTTPS certificates), so libraries onboarded earlier show no Python package and `--run-code` reports `CODE_NOT_RUN` for them. It now retries through `curl` (certificate checking stays on) and reports a failed lookup as a failure, not as "no such package". The libraries registered before the fix were not re-mapped.
2. **I replaced two registered snapshots by accident while testing** (`--force` on `attrs` and `black`). I restored both and checked each against its committed content hash. `--force` replaces whatever is registered under that name.
