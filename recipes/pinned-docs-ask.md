# Recipe: answer a coding question from pinned library docs (AI-facing)

You are an AI agent running or extending the `pinned-docs` project. Follow this file literally. If a step says STOP, stop and report; do not improvise past it. Human-facing companion: `recipes/pinned-docs-ask.card.md`. **Update both files in the same commit** (`scripts/check_pair.py` fails if only one changed or if either drifts from the code).

## 1. Executive summary
Goal: answer a question about one library at one pinned version using only that version's official docs, and make every claim checkable against a word-for-word quote.
What you may state: that each quote was **found** on the cited page (`QUOTES_FOUND`), plus any warnings the checks raised. What you must never state: that an answer is "verified", "correct" or "supported". The checks cannot show a quote *supports* its claim (measured: about half of `QUOTES_FOUND` answers on Flask had at least one claim its quote did not fully back).
Every number you report must come from a script output or a record file; otherwise label it `model-judgment` or `your-input`. Prefer "not implemented yet" to guessing.

## 2. Required reads (read in this order before acting)
1. `README.md` (the box at the top: what a good answer does and does not guarantee).
2. `recipes/pinned-docs-ask.card.md` (what can and cannot be verified; failure modes).
3. `data/libraries.lock.json` (which library versions are pinned; read the tag, commit and `content_sha256`).
4. `docs/ATTESTATION.md` (the verified-vs-inferred boundary: which output fields are records, script outputs, or model inferences).
5. The last entry of `FRICTIONAL.md` and the last 5 rows of `RUN_LOG.md` (what was done and what is open).

## 3. Phase gates
Each gate has a failure path. A gate with no failure path is decoration; the advisory item below is not a gate and is labelled as such.

**G0. Snapshot gate.** The library has a lock entry with `status` `ok`, and a manifest of at least 5 pages and 5,000 words. When `add` registers a library it also prints a NOTE if at least 30% of the folder's words are changelog pages or at least 40% of its pages look like contributor documentation (advisory: it caught node but missed cli/cli in the second onboarding batch).
Failure path: status `suspect_small` or `error`, STOP. Do not ask questions against it; report the manifest numbers. If `--lib` is an `owner/repo`, a git URL, a GitHub folder or file link (`github.com/o/r/tree/<ref>/docs`) or a Read the Docs link (`<project>.readthedocs.io/en/<version>/`) that is not registered, `ask` first onboards it (downloading only its docs folder; with `--project` it pins the version the project uses, otherwise the latest release); if onboarding refuses, status `ONBOARD_REFUSED`: nothing is registered, the model is **not called**, report the reason. `--no-onboard` forbids any download.

**G1. Version gate (only with `--project DIR`).** The version your project's dependency files give for this library is compared with the pinned docs' version.
Failure path: status `VERSION_MISMATCH` (a different minor or major version, or a declared range that excludes the pinned version): the model is **not called**; print the detail and the `pinned-docs add ... --tag <your version> --name <lib>@<version>` command that pins the right docs. Proceeds with a warning only on `--allow-version-mismatch`. Without `--project` the version is **unchecked**: say so.

**G2. Retrieval gate.** The question has at least 2 word tokens and at least one chunk matches it. For a history-type question (removed, deprecated, since which version, still available...) the model is also shown passages from the library's root-level changelog (`CHANGES`, `HISTORY`, `CHANGELOG`...) when one exists outside the docs folder (on by default; turn it off with `--no-history`; see `docs/LIBRARY_AGNOSTIC.md` sections 14 and 22). Quotes from the changelog are verified like any other, and the section title (the version) is shown to the model but is not quotable text.
Failure path: status `NO_CONTEXT`; the model is **not called**; tell the user the question was empty or the docs returned nothing. (A question with real words always retrieves the best chunks however weak, so a weak match still reaches the model. `--k N` changes how many chunks the model is shown; the default is 6, and in the benchmark raising it to 10 or 20 found the source passage more often.)

**G3. Contract gate.** The model reply contains a JSON object with either `refusal` or a non-empty `claims` list.
Failure path: retry once with the reason; if it fails again, status `REJECTED` and **no claim is shown as an answer**.

**G4. Quote gate.** Every claim's `quote` appears verbatim (whitespace-normalised only) on its cited `source` page (for a Jupyter notebook, "the page" is its converted cell text: markdown cells as written, code cells as code, outputs ignored; not the raw JSON), is at least 20 characters with 3 word tokens (a table row needs 2 tokens and a header the checker can find).
Failure path: retry once with the checker's verdict; if any quote still fails, status `REJECTED`.

**G5. Code gate (only with `--run-code`).** A guarded, sandboxed run of the snippet against the pinned version, with `DeprecationWarning` as an error.
Success is `CODE_OK` (it ran; that is all it means).
Failure path: statuses `CODE_ERROR`, `CODE_DEPRECATION`, `CODE_INCOMPLETE`, `CODE_MISSING_DEPENDENCY`, `CODE_TIMEOUT`, `CODE_UNSAFE`, `CODE_NOT_RUN`. With no OS sandbox the run is refused (`CODE_NOT_RUN`) unless `--allow-unsandboxed`. Report the status; never describe a failing snippet as working.

**G6. Ethics gate (before any commit, push or reported run).** `scripts/ethics_gate.py` exits 0.
Failure path: exit code 1 means the run does not happen: fix the listed failures, do not edit the gate to pass.

*Advisory, not a gate:* claim-vs-quote **warnings** (names the claim uses that its quote lacks; a quote cut off mid-sentence; low content-word overlap). They do not reject anything. Print every warning next to its claim. Their measured recall on Flask was 5 of 8 real problems, so a claim with no warning is not thereby supported.

## 4. Primary stored tools
| Command (verbatim) | Does |
|---|---|
| `python3 scripts/fetch_snapshots.py --only <lib>` | pins and sparse-clones a library's docs; writes `data/libraries.lock.json` |
| `.venv/bin/pinned-docs add <owner/repo, git URL, GitHub folder link or Read the Docs link> [--tag T] [--name N] [--docs D] [--suffixes S] [--no-pypi] [--force]` | onboards any library whose docs are text files in a git repo: finds the latest stable tag and the docs folder, fetches, sanity-checks, registers; **refuses with a reason** when it cannot |
| `.venv/bin/pinned-docs versions <project-dir>` | which version of each registered library the project uses vs the pinned docs |
| `.venv/bin/pinned-docs ask --lib <lib> --project <project-dir> [--allow-version-mismatch] "<question>"` | the pipeline with the version gate |
| `.venv/bin/pinned-docs manifest <snapshot-dir> --docs-subdir <dir>` | page count, word count, content hash |
| `.venv/bin/pinned-docs ask --lib <lib> "<question>"` | the full pipeline; writes `output/runs/*.json` and a `RUN_LOG.md` row |
| `.venv/bin/pinned-docs ask --lib <owner/repo> "<question>"` | same, onboarding the library first if it is not registered (a bare name such as `django` is never guessed into a repo, and a documentation website with no repository behind it is refused) |
| `.venv/bin/pinned-docs ask --lib <owner/repo> --ref main "<question>"` | for a docs-only repository with no release tags (a website's source): pins the docs to that branch's CURRENT COMMIT and says so on every answer; a dated snapshot, never a release |
| `.venv/bin/pinned-docs examples --lib <lib> [--dir <folder>]` | fetch the folder of example files the library's docs include from outside the docs folder (FastAPI's `docs_src/`); default: the folder most include directives point at |
| `.venv/bin/pinned-docs ask --lib <lib> --examples "<question>"` | for questions that ask for code, also search those example files (a separate index; quotes from them are verified against the file). Opt-in until its pre-registered test is run |
| `.venv/bin/pinned-docs ask --lib <lib> --per-part "<question>"` | for a question with several parts (sentences, "also ...", ", and how ..."), search for each part separately and fill the passage slots from all parts, so one part cannot crowd out the other (opt-in until its pre-registered test is run) |
| `.venv/bin/pinned-docs ask --lib <lib> --coverage "<question>"` | also ask the model to list the parts of a multi-part question the excerpts do not answer; printed as the model's own list, not checked against the docs (opt-in: in the pre-registered test it named an invented part in 12 of 12 questions but also listed gaps on 6 of 8 questions whose parts were both in the docs; see `docs/LIBRARY_AGNOSTIC.md` section 18) |
| `.venv/bin/pinned-docs ask --lib <lib> --no-history "<question>"` | do not search the library's root-level changelog for a history-type question (it is searched by default: in the first pre-registered test it answered more but 2 of 9 answers were wrong; in a second, fresh test it answered 12 of 12 with none wrong; `--history` is still accepted and does nothing) |
| `.venv/bin/pinned-docs ask --lib <lib> --retry-k 0 "<question>"` | `--retry-k` defaults to 20: if the model refuses, it retries once showing that many passages (one extra model call per refusal); `0` turns it off; a retried answer is reported as such |
| `.venv/bin/pinned-docs ask --lib <lib> --replay <file> "<question>"` | same, with recorded model replies (offline) |
| `.venv/bin/pinned-docs ask --lib <lib> --run-code --allow-unsandboxed "<question>"` | also run the snippet; the last flag only when no OS sandbox exists |
| `.venv/bin/pinned-docs check-quotes <answer.json> --snapshot <dir> --docs-subdir <dir>` | quote check on a saved answer |
| `python3 scripts/validate_evalset.py <eval.jsonl> <snapshot-dir>` | audits an eval set's answer key against the docs |
| `python3 scripts/run_eval.py --lib <lib> --eval <eval.jsonl> --mode both` | runs agent and plain-model baseline |
| `python3 scripts/onboard_batch.py` | runs `add` on the candidates in `data/onboarding_candidates.json` and records outcomes against predictions |
| `python3 scripts/gen_questions.py --n 15` | model-written retrieval questions for every registered library (key = verbatim docs sentence) |
| `.venv/bin/python scripts/retrieval_benchmark.py --variant <name>` | model-free retrieval benchmark across libraries; `--tuning-only` while choosing a variant |
| `.venv/bin/python scripts/spot_check.py run` | the end-to-end spot check on django, fastify, mdbook and tornado |
| `.venv/bin/python scripts/retry_eval.py run` and `... phase2` | the pre-registered refusal-retry test |
| `.venv/bin/python scripts/autodoc_exposure.py` | what share of each library's pages are autodoc directives (content not in the text) |
| `python3 scripts/ethics_gate.py --log` | privacy and honesty gate |
| `python3 scripts/check_pair.py` | recipe/card/code drift check |

**No stored script exists** for: tying a commit-pinned snapshot to a version (the version gate reports `UNPINNED_COMMIT` and compares nothing); documentation that is not text files in a git repo, including documentation websites on a custom domain with no Read the Docs project behind them (docs generated from code such as rustdoc/Javadoc/typedoc, websites; and the descriptions that Sphinx autodoc or mkdocstrings pull from source-code docstrings, which are not in the text); the code check for non-Python libraries; reading `yarn.lock`, `pnpm-lock.yaml`, `pom.xml`, `build.gradle`; a blind human check of claim support; `FAILURES.md`. Say "not implemented yet" if asked.

## 5. Workflow
1. Read section 2 in order.
2. Run `.venv/bin/pytest -q` and `python3 scripts/ethics_gate.py`. If either fails: STOP.
3. Check G0 for the library. Run `.venv/bin/pinned-docs versions <project-dir>` or pass `--project`. If the user's version is not the pinned tag and `--project` was not given, **say so before answering**: without it a mismatch is invisible. If the library is not registered, onboard it with `pinned-docs add`; if that refuses, report the refusal reason and stop.
4. Run `.venv/bin/pinned-docs ask --lib <lib> "<question>"`.
5. Report the printed status, every claim with its quote and source, and every WARNING, verbatim.
6. For code, only if asked: add `--run-code`; report the code status and that "ran" is not "correct".
7. Log the run (section 8).

## 6. Output contract
Model reply (JSON object, nothing else): `{"refusal": "<one sentence>"}` **or** `{"claims": [{"text", "quote", "source"}], "code": "<snippet>" | null}`.
Your report to the user must contain: status; library and pinned tag; for each claim, text, quote, source page, warnings; code status if run; the path of the `output/runs/*.json` record.
Must not contain: "verified", "correct", "confirmed", a pass rate without its script and file, or a claim the quote does not contain. A `REFUSED` status is **not** proof the docs are silent (a retrieval miss also refuses).

## 7. Verification checks
Run all before reporting results: `.venv/bin/pytest -q`; `python3 scripts/ethics_gate.py`; `python3 scripts/check_pair.py`; `python3 scripts/validate_evalset.py <eval.jsonl> <snapshot-dir>` for any eval file used. Report any WARN as a warning, never as a pass.

## 8. Logging rules
Every run appends a row to `RUN_LOG.md`: `| <ISO time> | <command> | <status or counts>; record <path> |`. The scripts do this themselves (`--log` for the gate); if you ran something by hand, add the row and mark it `(manual)`. Every working session adds a dated `FRICTIONAL.md` entry with the five labelled rows: **Attempts**, **Friction and response**, **Human and AI contributions**, **Learning and uncertainty**, **Evidence** (commit hashes, file paths). Say what actually happened; a failed attempt counts. Never commit `output/`, `data/snapshots/`, `data/venvs/`, `.env`.

## 9. Stop conditions
STOP and report when: any test or the ethics gate fails; a snapshot is `suspect_small`; `pinned-docs add` or an auto-onboarding `ask` refuses a library (status `ONBOARD_REFUSED`: its docs are not text files in a git repo, or are too small); status `VERSION_MISMATCH` and the user has not pinned their version or allowed the mismatch; a model reply fails G2 or G3 twice; `--run-code` has no sandbox and the user has not allowed `--allow-unsandboxed`; a number you are about to print has no source file or script; you are asked to certify honesty or sign the attestation (a human signs it); a step needs a credential or API key (none is ever used: model calls go through `claude -p` only).
