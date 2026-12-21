# Card: Pinned Docs, Cited Answers (human-facing)

Companion to `recipes/pinned-docs-ask.md` (the AI-facing instructions). The two are updated in the same commit; `scripts/check_pair.py` fails otherwise.

## Purpose
Answer a coding question about one library, pinned to one version, from that version's official docs, with a word-for-word quote for every claim, so you can check the answer yourself instead of trusting it.

## What it can verify
- That each quote exists, whitespace aside, on the page it cites in the pinned snapshot (`QUOTES_FOUND`). Tested on 25 libraries: no genuine quote rejected and no broken quote missed in 50 runs (`reports/all_libraries.md`). Near-tautological for text that is not on the page.
- That a code snippet ran, or did not, under the pinned version with `DeprecationWarning` as an error (opt-in `--run-code`): known-answer tests on real `pydantic==2.14.1`.
- Warnings (advisory): a claim names something its quote lacks, a quote stops mid-sentence, a claim shares few words with its quote.

## What it cannot verify
- That a quote **supports** its claim. On the Flask test set, 8 of 16 `QUOTES_FOUND` answers had a claim its quote did not fully back, and the warnings caught 5 of 8 problems at best.
- That the docs text contains the API reference: libraries whose reference is written as Sphinx `autodoc` or mkdocstrings directives keep those descriptions in source-code docstrings, not in the text this tool reads. 14 of 41 registered libraries have such directives on 10%+ of their pages (`reports/autodoc_exposure.md`); `pinned-docs add` warns when it sees this.
- That a notebook quote matches the raw `.ipynb` file byte for byte: quotes from notebooks are checked against the converted cell text (markdown as written, code as code, outputs ignored), which is what a reader sees in the cell, not the escaped JSON.
- That a claim does not **contradict** its quote (negation is invisible to text matching; proven in `docs/BREAK_ATTEMPT.md`).
- That a `REFUSED` answer is right: the docs may cover the question and retrieval may have missed it (2 cases found).
- That your installed version matches the pinned one, **unless** you pass `--project`: it then reads your dependency files (requirements, pyproject, lockfiles, package.json, go.mod, Cargo, Gemfile.lock) and stops on a real mismatch. A range such as `>=2,<3` says only that the pinned version is allowed, not what you have installed.
- That onboarding chose the right docs folder and tag: it is a heuristic, checked on 17 unseen libraries (14 registered, 3 refused, and three defects of its own found and fixed). It refuses docs generated from code and sites with no repository behind them.
- That a snippet that ran is correct, or that the model's claim is true in the world: it only compares against the docs.

## Dependencies
Python 3.10+, git (`packaging` and, on Python 3.10, `tomli` install automatically). Model-backed steps need a logged-in `claude` CLI (your plan's usage; **no API key**, none is read). `fetch_snapshots.py` and `--run-code` (first time) need the internet. The 86 offline tests need neither a model nor a network. `--run-code` is sandboxed only on macOS.

## Annotated commands
```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'     # install
.venv/bin/pytest -q                                           # tests, offline, no model
python3 scripts/fetch_snapshots.py --only pydantic            # needs internet: pin and clone the docs
.venv/bin/pinned-docs ask --lib pydantic "What replaced dict()?"   # needs claude; prints status, claims, quotes, warnings
.venv/bin/pinned-docs ask --lib pydantic --run-code "..."      # also runs the snippet in a sandbox (macOS) at the pinned version
.venv/bin/pinned-docs add psf/requests                       # onboard ANY library with text docs in git; refuses with a reason if it cannot
.venv/bin/pinned-docs add https://github.com/pallets/flask/tree/main/docs   # a GitHub folder link: the repo, and that docs folder (a branch means "latest release")
.venv/bin/pinned-docs add https://attrs.readthedocs.io/en/25.1.0/          # a Read the Docs link: looks up the source repo, pins the link's version (en/3.1.x = newest 3.1 release)
.venv/bin/pinned-docs add psf/requests --tag v2.28.0 --name requests@2.28.0 --docs docs --no-pypi --force   # options: pin a version, rename, name the docs folder, skip the PyPI lookup, replace an entry
.venv/bin/pinned-docs versions ./my-project                   # which version of each registered library your project uses
# ask accepts owner/repo too: it onboards the library first (pinning your version with --project); never a bare name
.venv/bin/pinned-docs ask --lib pallets/werkzeug --project ./my-project --no-onboard "..."   # --no-onboard: never download, the library must already be registered
.venv/bin/pinned-docs ask --lib django --retry-k 0 "..."   # --retry-k defaults to 20: a refusal is retried once with 20 passages (one extra model call); 0 turns it off
.venv/bin/pinned-docs ask --lib pydantic --project ./my-project "..."   # stops (VERSION_MISMATCH) if your version differs from the pinned docs
.venv/bin/pinned-docs ask --lib pydantic --project ./my-project --allow-version-mismatch "..."   # answer anyway, with a warning
.venv/bin/pinned-docs ask --lib reactjs/react.dev --ref main "..."   # a docs-only repo with no releases: pinned to the CURRENT COMMIT of main, labelled a snapshot, never a version
.venv/bin/pinned-docs ask --lib flask "When was before_first_request removed?"   # a history question also searches the changelog (CHANGES.rst) by default; add --no-history to skip it, see FM9
.venv/bin/pinned-docs examples --lib fastapi [--dir docs_src]   # once: fetch docs_src/, the code the docs include from outside the docs folder
.venv/bin/pinned-docs ask --lib fastapi --examples "Show me an example of OAuth2 JWT login"   # also searches those example files for code questions (opt-in)
.venv/bin/pinned-docs ask --lib flask --per-part "How do I register a blueprint? Also how do I use the session?"   # search each part of the question separately (opt-in)
.venv/bin/pinned-docs ask --lib requests --coverage "How do I set retries and timeouts?"   # also lists parts of the question the excerpts do not answer (the model's own list, unchecked; opt-in)
.venv/bin/pinned-docs ask --lib django --k 10 "..."   # show the model 10 passages instead of 6 (more recall, longer prompt; effect on answer quality untested)
.venv/bin/pinned-docs manifest data/snapshots/pydantic        # page/word counts and content hash of a snapshot
.venv/bin/pinned-docs ask --lib pydantic --replay recorded.json "..."   # same pipeline with recorded model replies, offline
.venv/bin/pinned-docs check-quotes answer.json --snapshot data/snapshots/pydantic   # quote check only, offline
python3 scripts/ethics_gate.py                                # privacy + honesty gate; exit 1 = stop
python3 scripts/check_pair.py                                 # recipe, card and code agree?
```

## What it produces
A printed answer with one status. **Answer statuses:** `QUOTES_FOUND` (every quote found on its page; not "verified"), `REFUSED` (the model says the docs are silent; unchecked), `REJECTED` (failed the checks twice; claims withheld), `NO_CONTEXT` (empty or one-token question, or retrieval found nothing; model not called), `VERSION_MISMATCH` (your project's version differs from the pinned docs; model not called), `ONBOARD_REFUSED` (auto-onboarding could not find usable docs; nothing registered, model not called), `ERROR` (the model could not be run). **Code statuses (with `--run-code`):** `CODE_OK`, `CODE_ERROR`, `CODE_DEPRECATION`, `CODE_INCOMPLETE`, `CODE_MISSING_DEPENDENCY`, `CODE_TIMEOUT`, `CODE_UNSAFE`, `CODE_NOT_RUN`. Plus claims, quotes and warnings; `output/runs/<time>-<lib>.json` (everything the model was given and returned; gitignored); a row in `RUN_LOG.md`; for evals, `reports/eval/*/results.json`.

## Failure modes
### FM1. Drift
The instructions, this card, the code and the docs fall out of step. It has happened: the status `VERIFIED` was renamed `QUOTES_FOUND` after the evidence showed it overclaimed, and the README still said "15 tests" after the suite grew to 90. A pinned snapshot can also drift from the live docs. **Catch:** `scripts/check_pair.py` (statuses, flags, gates and failure paths appear in both files), `scripts/ethics_gate.py` (every ledger number recomputed), and the lock file's `content_sha256`.

### FM2. Contract-violation
The model breaks the reply contract: non-JSON, a refusal with claims, a claim stretching past its quote, or, after a rejected fabricated quote, the same false claim with a real unrelated quote ("laundering"; reproduced in `docs/BREAK_ATTEMPT.md`). **Catch:** G2/G3 reject malformed or unfound quotes after one retry; the overlap and name warnings flag the rest, but only 77% of same-page laundering.

### FM3. Retrieval miss that looks like honesty
The right passage is not among the 6 chunks, the model refuses truthfully about what it saw, and the answer is wrong. Measured across 39 libraries: the source passage is outside the top 6 for about 15% of questions, and about 34% of the harder, less-worded-alike ones; in the end-to-end spot check 3 of 32 answerable questions were wrongly refused (key passage ranked 8th, 11th and 51st). **Catch:** the refusal retry (default `--retry-k 20`) recovered 6 of 8 such cases in a pre-registered test, so a `REFUSED` has already been tried with 20 passages; still compare it against the docs yourself.

### FM4. A real quote that says the opposite
The checker passes "iterables of pairs still pass validation" next to a quote saying they no longer do. The live model never did this in 5 tries, but nothing prevents it. **Catch:** read the quotes.

### FM5. Wrong version, silently
You are on a different release than the pinned docs and the tool does not know. **Catch:** pass `--project DIR` and the version gate compares your dependency files with the pinned docs (and tells you the `add` command to pin your version). Without `--project` the CLI prints "version not checked". A declared range (`>=2,<3`) cannot reveal your installed version, and lockfile formats it does not read (yarn, pnpm, Maven, Gradle) are invisible.

### FM8. The API reference is not in the text
Libraries documented with Sphinx autodoc or mkdocstrings (celery 62% of pages, rich 57%, werkzeug 47%, pydantic 37%, sqlalchemy 31%...) keep "what does this function do" in source-code docstrings. The page holds `.. autofunction:: secure_filename` and nothing else, so the tool honestly refuses (seen live on werkzeug), and my retrieval benchmark does not test these questions because its sampler skips directive-only paragraphs. **Catch:** onboarding prints the share of such pages; for those questions read the library's own docs.

### FM9. A changelog quote and a version number
For "when was X removed?" questions the tool also searches (by default since the second pre-registered test; `--no-history` turns it off, and the old `--history` is still accepted and does nothing) the library's root-level changelog (Flask's `CHANGES.rst`, Pydantic's `HISTORY.md`). The version a change belongs to is usually the section title, which the model is shown but which is not part of any quote, so a claim like "removed in 2.3.0" can carry a version its quote does not contain (the warnings flag this). A changelog that is not at the repository root, or is only a pointer to a file elsewhere, is not found. A docs-only repository pinned with `--ref` is a snapshot of a branch at one commit, not a release: version questions about it cannot be tied to a release, and the version gate says `UNPINNED_COMMIT`.

### FM10. The coverage list over-reports
With `--coverage` the model lists the parts of a question the excerpts do not answer. The list is its own statement and is not checked. It named an invented part in 12 of 12 test questions, but also listed gaps on 6 of 8 questions whose parts were both in the docs: often the six retrieved passages covered only one part (a retrieval miss, not silent docs), sometimes it asked for more than the question did. Without the flag, a part the excerpts lack is silently omitted.

### FM7. Onboarding registers the wrong docs
`pinned-docs add` finds the docs folder and tag by heuristics (and translates GitHub and Read the Docs links into a repo, a release and a folder; a link to a branch such as `main` or to Read the Docs `latest` is not a release, so the latest release tag is used, and it says so; a custom-domain website cannot be translated at all). Found by reading the first run on 17 unseen libraries: a stale tag from an old naming scheme (svelte `v3` vs `svelte@5`), translated copies counted as pages (axios), and a sub-folder chosen over its siblings. All fixed, but another layout can fool it. **Catch:** it prints the folder, file types, counts and tag it chose and why; check them. It refuses (registers nothing) when the docs are missing, too small, or in an unsupported format.
A second batch of 16 libraries found two ways this fails quietly: `cli/cli` registered contributor documentation (install from source, triage, release process) because that is what its `docs/` folder holds, and `nodejs/node` registered `doc`, 57% of which is changelogs, instead of `doc/api`. `add` now prints a NOTE when at least 30% of the words are changelog pages or at least 40% of pages look like contributor documentation; it fired on node and did not fire on cli/cli (39%).

### FM6. Code runs outside the sandbox
Model-written code runs as you if no OS sandbox exists and you pass `--allow-unsandboxed`; the static guard failed 5 of 5 bypass attempts. **Catch:** the default refuses to run unsandboxed.

## Sign-off
This card does not certify honesty. A human signs `docs/ATTESTATION.md`.
