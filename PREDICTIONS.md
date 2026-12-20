# Predictions

Predicted by Claude (not by the author) on 2026-12-20, before running `scripts/onboard_batch.py`. "Registered" means the onboarding command registers a snapshot with a docs folder that looks right to a human reader; "refused" means it refuses with a reason. Outcomes are appended after the run; nothing above an "After the run" line is rewritten.

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pallets/jinja` end in `registered`?
Expected result: registered
Confidence and reason: 90%, reStructuredText docs under docs/, tags like 3.1.6
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (13 pages, 3.1.6); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pytest-dev/pluggy` end in `registered`?
Expected result: registered
Confidence and reason: 50%, docs/ is small; may fall under the 5000-word floor
## After the run — append, do not rewrite above
Actual output and evidence path: refused: docs/ holds only 2 .rst and 1 .txt file, too small to answer from; `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: I was only 50% sure; docs are tiny
Prediction held: no

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add python-poetry/poetry` end in `registered`?
Expected result: registered
Confidence and reason: 85%, markdown docs under docs/
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (16 pages, 2.5.3); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pypa/pip` end in `registered`?
Expected result: registered
Confidence and reason: 80%, rst docs under docs/html
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/html (91 pages, 26.3.1); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add encode/django-rest-framework` end in `registered`?
Expected result: registered
Confidence and reason: 85%, markdown docs under docs/, tags like 3.16.0
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (69 pages, 3.18.3); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add fastify/fastify` end in `registered`?
Expected result: registered
Confidence and reason: 90%, markdown docs under docs/ (JavaScript library)
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (42 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add vitejs/vite` end in `registered`?
Expected result: registered
Confidence and reason: 80%, markdown docs under docs/ (TypeScript)
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (58 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add axios/axios` end in `refused`?
Expected result: refused
Confidence and reason: 60%, I believe the docs live in a separate site, not a folder in this repo
## After the run — append, do not rewrite above
Actual output and evidence path: FIRST RUN registered 142 'pages', of which 102 were es/fr/zh translations; after a fix, docs/pages (34 pages). I predicted refusal; it has docs in the repo; `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: wrong prediction, and the first result was also wrong
Prediction held: no

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add expressjs/express` end in `refused`?
Expected result: refused
Confidence and reason: 85%, docs are in a different repository
## After the run — append, do not rewrite above
Actual output and evidence path: refused: no docs folder (docs live elsewhere); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add sveltejs/svelte` end in `registered`?
Expected result: registered
Confidence and reason: 60%, monorepo tags like svelte@5.1.2 should trigger the loose-tag fallback; docs in documentation/docs
## After the run — append, do not rewrite above
Actual output and evidence path: FIRST RUN registered, but with the stale tag v3.59.2 and only site/content/tutorial; after two fixes: svelte@5.63.0, documentation/docs (108 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: I expected the tag fallback to work; it silently picked an old tag scheme
Prediction held: partly

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add traefik/traefik` end in `registered`?
Expected result: registered
Confidence and reason: 80%, markdown under docs/content (Go)
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/content (175 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add prometheus/prometheus` end in `registered`?
Expected result: registered
Confidence and reason: 70%, markdown under docs/ (Go)
## After the run — append, do not rewrite above
Actual output and evidence path: registered docs/ (30 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add spf13/cobra` end in `registered`?
Expected result: registered
Confidence and reason: 55%, markdown docs exist but may be thin or spread out
## After the run — append, do not rewrite above
Actual output and evidence path: registered site/content (13 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add rust-lang/mdBook` end in `registered`?
Expected result: registered
Confidence and reason: 70%, guide/src markdown (Rust tool)
## After the run — append, do not rewrite above
Actual output and evidence path: registered guide/src (35 pages); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add tokio-rs/axum` end in `refused`?
Expected result: refused
Confidence and reason: 80%, API docs are rustdoc, not text files
## After the run — append, do not rewrite above
Actual output and evidence path: FIRST RUN registered with the stale tag v0.4.0; after a fix axum-v0.8.9 with 21 pages of markdown from axum/src/docs. I predicted refusal; markdown docs are in the source tree; `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: wrong prediction, and the first result had a stale tag
Prediction held: no

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add spring-projects/spring-boot` end in `refused`?
Expected result: refused
Confidence and reason: 85%, docs are AsciiDoc (.adoc), which is unsupported
## After the run — append, do not rewrite above
Actual output and evidence path: refused, but for a misleading reason at first (a stray .md); now: docs are mostly .adoc (217 files), not supported yet; `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: right outcome, wrong stated reason on the first run
Prediction held: yes

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add rails/rails` end in `registered`?
Expected result: registered
Confidence and reason: 75%, guides/source markdown (Ruby)
## After the run — append, do not rewrite above
Actual output and evidence path: registered guides/source (75 pages, 383k words); `reports/onboarding_results_first_run.md`, `reports/onboarding_rerun.txt`
Difference from prediction: none
Prediction held: yes
