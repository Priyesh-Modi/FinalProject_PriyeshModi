# Predictions

Predicted by Claude (not by the author) on 2026-12-20, before running `scripts/onboard_batch.py`. "Registered" means the onboarding command registers a snapshot with a docs folder that looks right to a human reader; "refused" means it refuses with a reason. Outcomes are appended after the run; nothing above an "After the run" line is rewritten.

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pallets/jinja` end in `registered`?
Expected result: registered
Confidence and reason: 90%, reStructuredText docs under docs/, tags like 3.1.6

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pytest-dev/pluggy` end in `registered`?
Expected result: registered
Confidence and reason: 50%, docs/ is small; may fall under the 5000-word floor

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add python-poetry/poetry` end in `registered`?
Expected result: registered
Confidence and reason: 85%, markdown docs under docs/

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add pypa/pip` end in `registered`?
Expected result: registered
Confidence and reason: 80%, rst docs under docs/html

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add encode/django-rest-framework` end in `registered`?
Expected result: registered
Confidence and reason: 85%, markdown docs under docs/, tags like 3.16.0

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add fastify/fastify` end in `registered`?
Expected result: registered
Confidence and reason: 90%, markdown docs under docs/ (JavaScript library)

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add vitejs/vite` end in `registered`?
Expected result: registered
Confidence and reason: 80%, markdown docs under docs/ (TypeScript)

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add axios/axios` end in `refused`?
Expected result: refused
Confidence and reason: 60%, I believe the docs live in a separate site, not a folder in this repo

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add expressjs/express` end in `refused`?
Expected result: refused
Confidence and reason: 85%, docs are in a different repository

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add sveltejs/svelte` end in `registered`?
Expected result: registered
Confidence and reason: 60%, monorepo tags like svelte@5.1.2 should trigger the loose-tag fallback; docs in documentation/docs

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add traefik/traefik` end in `registered`?
Expected result: registered
Confidence and reason: 80%, markdown under docs/content (Go)

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add prometheus/prometheus` end in `registered`?
Expected result: registered
Confidence and reason: 70%, markdown under docs/ (Go)

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add spf13/cobra` end in `registered`?
Expected result: registered
Confidence and reason: 55%, markdown docs exist but may be thin or spread out

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add rust-lang/mdBook` end in `registered`?
Expected result: registered
Confidence and reason: 70%, guide/src markdown (Rust tool)

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add tokio-rs/axum` end in `refused`?
Expected result: refused
Confidence and reason: 80%, API docs are rustdoc, not text files

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add spring-projects/spring-boot` end in `refused`?
Expected result: refused
Confidence and reason: 85%, docs are AsciiDoc (.adoc), which is unsupported

## Before the run
Date: 2026-12-20
Question: Will `pinned-docs add rails/rails` end in `registered`?
Expected result: registered
Confidence and reason: 75%, guides/source markdown (Ruby)
