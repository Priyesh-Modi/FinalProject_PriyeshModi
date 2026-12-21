# Blind check result: the author's reading against mine

**What was done.** On 2026-12-20 the author rated 45 claims in 20 answers (Y / P / N, from each claim's quote alone) without seeing my labels. 16 answers were ones I had labelled earlier; 4 were controls (one claim's quote swapped for a quote from another answer, wrong by construction). The sheet, the plan and my key were committed first (`data/blind_check_plan.json`); the ratings are in `data/eval/blind_check_responses.txt`; the scoring is `scripts/blind_check.py score` -> `reports/blind_check.json`.

**Result** (16 real answers)
| | author | me |
|---|---|---|
| answers fully supported (every claim Y) | **5/16** | **9/16** |

- Agreement on "fully supported" vs "anything less": **12/16**; Cohen's kappa **0.522**.
- **Every disagreement is in one direction**: 4 answers I labelled SUPPORTED, the author rated lower (3 as WEAK, 1 as UNSUPPORTED). None the other way.
- Controls: **3/4** rated not fully supported, and 3 of 4 got an N on the swapped claim. The one missed (A03.1) had a quote about a loop condition under a claim about `do_not_call_in_templates`, rated Y: so the author's own ratings carry some noise too, and the 12 of 16 does as well.
- All claims: 23 Y, 18 P, 4 N.

**The four disagreements, with my reading of each against its quote**
- A05 (mdbook-08): the claim adds "the search icon in the menu bar also opens it"; the quote does not say so. The author's P is right; I missed it.
- A08 (tornado-13): the claim "the limit applies whether or not a streaming_callback is used" rests on a mid-sentence fragment that never names the limit. The author rated N; I would say P. Not fully supported either way.
- A12 (fastify-09): the claim adds "Static routes are checked first"; not in its quote. The author's P is right.
- A17 (rails-08): the claims add "an image embedded in an HTML page" and "so the file is downloaded by default". The author's P is defensible.

**Corrected ratings, reported beside the first.** After seeing the report above, the author said two lines were typos and sent corrected ratings: **A03.1 Y to N** (the missed control) and **A08.3 N to Y** (one of my four disagreements); no other line changed (checked line by line). Scored separately (`data/eval/blind_check_responses_corrected.txt`, `reports/blind_check_corrected.json`): agreement **13/16**, kappa **0.636**, controls **4/4** caught, author fully supported **6/16** against my 9/16. The three remaining disagreements (A05, A12, A17) are the same ones and still all in the same direction. A typo of this kind is plausible, but both changed lines are exactly the two my first report drew attention to, so the corrected sheet is **not blind for those two lines**. The figures from the first submission, which is the one the pre-registered plan scored, stay the headline; the corrected ones are a sensitivity check. Either way my labels were too generous and none of the disagreements goes the other way.

**What this changes.** My SUPPORTED labels were too generous: in this sample 4 of my 9 would be downgraded. Applied to the figures that rest on my labels (the README's "18 fully supported, 11 with a claim beyond its quote" in the 4-library spot check, and the retry test's labels), the supported counts are **upper bounds**, and the true share is probably lower. I have not re-labelled the other answers, and 16 answers is a small sample, so I do not extrapolate a corrected figure. The numbers I had printed are left as they were, with this note beside them.

**Limits.** 16 answers (plus 4 controls) from one library family of earlier labels; the author read quotes only, as a user would; one rater, who missed one blunt control; I know my own labels and the author did not; kappa on 16 items is a rough figure.

## Precision and recall of the tool's warning (computed from your ratings)
**Definitions, fixed before the numbers were computed** (`scripts/warning_pr.py`): the unit is a claim in the 16 real answers (37 claims; the 4 controls are excluded); a claim is a *true positive label* when the author rated it P or N (not fully backed by its quote); the tool *predicts positive* when the saved run put at least one WARNING on that claim.

| Your ratings | Precision (warned claims that you found not fully backed) | Recall (not-fully-backed claims the tool warned about) | Specificity (fully backed claims left unwarned) |
|---|---|---|---|
| first submission | **7/10** | **7/17** | 17/20 |
| corrected | **7/10** | **7/16** | 18/21 |

So when the tool warns, it is usually right (7 of 10), but it **misses more than half** of the claims you found not fully backed (recall 7/17 to 7/16). This is lower than the "roughly half" I had reported from my own labels (4 of 8 in the Flask test). Treat the absence of a warning as no evidence that a claim is supported.
**Limits:** 37 claims from 16 answers; one rater who read the quote only; the corrected ratings are not blind for two lines; the answers come from the spot check and the retry test, not a random sample of all answers; precision and recall move by several points if one rating changes.
