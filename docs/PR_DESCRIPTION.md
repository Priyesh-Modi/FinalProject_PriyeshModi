# PR: Pinned Docs, Cited Answers (branch `contrib/priyesh-m-pinned-docs`)

## The gap it closes
Asked how to use a library, a language model answers from memory: it cannot say which version it means, and it can invent an API that does not exist. The reader finds out when the code fails. This PR is a command-line tool that answers a coding question from the library's **own documentation pinned to one release**, and prints a verbatim quote for every claim. A script, not the model, checks that each quote exists word for word on the page it cites; if any quote is missing the answer is withheld, and when the docs are silent the tool refuses instead of guessing.

## Course chapters it draws on
Chapter numbers are taken from the assignment text itself, not from my reading of the book:
- **Ch 16, "The Build and the Honest Run":** whether the model "can verify this against reality, or only against itself". The quote checker is the part that does not trust the model; the honest run and break attempt are in `docs/HONEST_RUN.md` and `docs/BREAK_ATTEMPT.md`.
- **Ch 14 and Ch 4:** the assignment lists a "recipe-card drift checker" under these chapters. `scripts/check_pair.py` ties the AI recipe (`recipes/pinned-docs-ask.md`) to the human card (`recipes/pinned-docs-ask.card.md`) and to the code, and fails when they drift.

## The verified-versus-inferred boundary
- **Script-checked:** that each quote exists on its cited page (`src/pinned_docs/quotes.py`); the retrieval ranking; that every number in the repository's documents matches its record (`data/claims_ledger.json`, recomputed by `scripts/ethics_gate.py`).
- **Model output, labelled as such:** the claims themselves, a refusal ("the docs are silent"), and the `not_covered` list. None of these is checked against reality.
- **Judgment, not computed:** the hand-labels of answer quality (written by Claude on the author's behalf, one labeller) and the author's own blind ratings of 45 claims. The full table is in `docs/ATTESTATION.md`; the attestation is signed by the author, not by a tool.

## The one limitation it cannot verify
**Whether a claim follows from its quote.** A quote can exist on the cited page and still not back what is claimed. In the author's blind check of 16 answers that Claude had labelled, the author and the labels agreed on 12 (Cohen's kappa 0.522), and every disagreement went one way: the "supported" labels were too generous (the author rated 5 of 16 answers fully supported where Claude had rated 9). The author later corrected two lines as typos, after seeing the first report; both versions are reported (13 of 16 agreed after the correction). The tool's warnings catch some of these cases and miss others. See `docs/blind_check/RESULT.md`.

## What was checked before this PR (at commit `2d79aef`)
- `pytest`: 217 passed, 4 skipped (no model, no network, no API key needed)
- `scripts/check_pair.py`: 27 checks, 0 failing
- `scripts/ethics_gate.py`: 209 checks, 0 failing, 1 warning (the author's name and email are in every commit). The attestation was signed by the author on GitHub in commit `2d79aef`, and the gate's "signed by a human" check passes; it only checks that the signature line is filled in
- `scripts/plausibility_audit.py`: 16 checks, 0 failing
- The instructor's `frictional audit` on a fresh clone: "No next steps follow from what this audit could check." The audit's `--run` container mode was not run (no Docker on the machine used).
Counts change as commits are added; rerun the scripts for the current figures.

## Not adopted, and why
Several things I built stayed off by default because they failed a rule I wrote before running the test: prefix/abbreviation matching, `--coverage` (over-reports gaps), `--per-part` and `--examples` (retrieval below the bar). Changelog search became the default only after a second test passed. Each result, including the failures, is in `docs/LIBRARY_AGNOSTIC.md` and `FRICTIONAL.md`.

## How to run it
`README.md`, section 2. Steps that need a model or the internet are marked there.
