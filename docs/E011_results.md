# E011 scientific validation and human evaluation

## Selection protocol and freeze

The primary criterion is equal-batch mean official objective over B03, B04 and B05. Examine worst-batch objective, cold-start ranking, economic loss and probabilistic performance as diagnostics. Retain the strongest alternative with a different ranking and probability model. This protocol is retrospective because E010 results were already available. It selects candidates for future evaluation without providing independent confirmation. No B06 ranking or outcome information entered selection.

| Configuration | B03 objective | B04 objective | B05 objective | Mean |
|---|---:|---:|---:|---:|
| E001 reference | .2427 | .2067 | .2834 | .2443 |
| E002-C frozen primary | .2688 | .2388 | .2900 | .2659 |
| Category + merchant frozen challenger | .2500 | .2225 | .3138 | .2621 |

The primary uses E001 probabilities and expected-gain ranking, with the existing policy-intervention regressor flipping the fulfillment floor decision when predicted benefit exceeds **0.75**. Its ranking, log loss, Brier and ECE are identical to E001 by construction. The challenger uses strictly earlier labeled category/merchant evidence and E006-I regularization (15 leaves, minimum 100 samples per leaf, L1 1, L2 10), with expected-gain ranking and minimum expected-cost decisions. It improves probability metrics across these cohorts, but earns zero decision increment in B03 and underperforms E002-C on the objective in B03 and B04. E001 and all original variants remain available.

## Paired uncertainty

Fit each fixed configuration once per historical batch using earlier training batches only. Resample target shops with replacement within cold/seen strata, retaining whole shops, and apply each replicate to all candidates. Shop strata and the earlier fitted models remain fixed. Recompute subgroup merging, normalized category ranking, the cold-start rank and economic anchors with the official evaluator in each replicate. Duplicate observations receive distinct synthetic IDs preserving lexical tie order between original IDs. Fixed seed 11011 and 999 paired replicates per cohort. There were 1,779, 1,565 and 2,049 target shops, of which 646, 437 and 576 were cold.

Deltas below are candidate minus comparator, with pointwise 95% paired percentile intervals. Higher is better for ranking, decision increment and objective. Lower is better for the probabilistic losses and ECE.

| Batch | Comparison | Ranking | Decision increment | Objective |
|---|---|---|---|---|
| B03 | E002-C − E001 | 0 exactly | +.0652 [−.0300, +.1023] | +.0261 [−.0120, +.0409] |
| B04 | E002-C − E001 | 0 exactly | +.0802 [.0000, +.1254] | +.0321 [.0000, +.0502] |
| B05 | E002-C − E001 | 0 exactly | +.0167 [−.0500, +.0812] | +.0067 [−.0200, +.0325] |
| B03 | Category/merchant − E001 | +.0123 [−.0436, +.0605] | .0000 [−.0657, +.0225] | +.0074 [−.0362, +.0348] |
| B04 | Category/merchant − E001 | +.0121 [−.0407, +.0619] | +.0212 [−.0272, +.0746] | +.0158 [−.0246, +.0515] |
| B05 | Category/merchant − E001 | +.0317 [−.0135, +.0694] | +.0285 [−.0194, +.0764] | +.0305 [−.0020, +.0602] |
| B03 | Category/merchant − E002-C | +.0123 [−.0436, +.0605] | −.0652 [−.1064, +.0035] | −.0187 [−.0561, +.0216] |
| B04 | Category/merchant − E002-C | +.0121 [−.0407, +.0619] | −.0590 [−.1116, +.0183] | −.0163 [−.0519, +.0307] |
| B05 | Category/merchant − E002-C | +.0317 [−.0135, +.0694] | +.0118 [−.0527, +.0728] | +.0238 [−.0187, +.0559] |

Category/merchant versus either structured candidate:

| Batch | Cold-start rank | Log loss | Multiclass Brier | Top-label ECE (10 bins) |
|---|---|---|---|---|
| B03 | −.0092 [−.0637, +.0544] | −.0204 [−.0322, −.0086] | −.0097 [−.0159, −.0031] | −.0296 [−.0434, −.0172] |
| B04 | +.0824 [−.0262, +.1027] | −.0408 [−.0523, −.0288] | −.0206 [−.0277, −.0137] | −.0252 [−.0376, −.0091] |
| B05 | +.0586 [−.0257, +.1122] | −.0224 [−.0344, −.0119] | −.0111 [−.0179, −.0045] | −.0234 [−.0356, −.0070] |

The category/merchant comparison changed direction across cohorts. Women Apparel adjusted ranking deltas were −.0475, −.0189 and +.0202. Home & Living had a B04 point delta of +.1321 [−.0129, +.2703]. Beauty & Health had a B03 point delta of −.1010 [−.1843, +.0973]. All inspected category and cold-ranking intervals contained zero. Unclipped economic loss for E002-C on B04 improved by −.0650 [−.1239, −.0007] per item versus E001, while the clipped objective interval reached zero. Full category, cost and probabilistic results are in local logs/e011-paired/B03.json through B05.json, with point estimates and interval replicate counts.

The intervals are conditional on fitted models, fixed cohorts and earlier data. Shop resampling addresses within-shop dependence and assumes exchangeability within each stratum. It does not account for shared shocks across shops, training variation or later-batch shift. Top-K, clipping and top-label ECE produce non-smooth summaries, and ECE depends on binning. These are exploratory, unadjusted intervals across multiple comparisons and previously examined cohorts. They do not establish a confirmatory winner or statistical significance.

## Copilot audit

A live December 8 UTC request returned FRED/BLS footwear CPI series CUUR0000SEAE. The matched September 2026 and September 2025 observations were 154.506 and 149.463. The engine recomputed +3.3741% and checked the endpoint, US category, date and quoted values. It classified the observation as current weak macro evidence. In an analyst probe an explicit 3% price-risk cap moved the recommendation from allow to reject while listing eligibility stayed allow. The endpoint did not give a publication vintage. This probe contributes no participant interaction or reversal.

Existing automated fixtures passed relevance, incorrect endpoint and category, provenance, stale/future observations, interrupted retrieval, duplicate attestations, conflict, missing evidence and overrides. Five synthetic reversal paths passed. Explanations show named checks, evidence relation and explicit abstention. The prior Edge walkthrough confirms the UI displays the paths. It does not measure whether those explanations help real buyers. Buyer assertions still require independent manual artifact inspection even when their item, audit check, timestamp and reference are internally consistent.

The E011 adjudication command now requires an evidence-verification result and participant-reported usefulness rating and assessment. Reversal credit requires an explicit reviewer confirmation, verified evidence, and a complete allow↔reject trace. Generic review, overrides, abstentions and fixtures supply no reversal credit. See the E011 reviewer protocol in COPILOT.md. The verified human count remains **0 interactions and 0 reversals**.

## Reproduction

Run in the existing virtual environment from the repository root. Use a new output directory for a repeat statistical run.

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe -B -m evaluation.e011_paired --package $package --out logs/e011-repeat --repetitions 999 --seed 11011
.venv/Scripts/python.exe -B -m evaluation.e011_candidate --data-dir logs/e009-demo/data --variant e002c-policy --out logs/e011-primary.csv
.venv/Scripts/python.exe -B -m evaluation.e011_candidate --data-dir logs/e009-demo/data --variant category-merchant-reg --out logs/e011-challenger.csv
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

Keep the candidate files local and validate with the official validator. The public data directory can be built using the E009 launch instructions. The production E001 submission entry point and all original experiments remain unchanged by E011.

The official validator accepted both frozen candidates on all 3,000 unlabeled B06 rows. This was a format-only check. All 10 automated tests passed after the adjudication changes.
