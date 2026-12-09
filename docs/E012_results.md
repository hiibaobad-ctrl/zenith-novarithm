# E012 independent replication and robustness audit

## Replication result

An independent NumPy scorer and shop sampler reproduced E011's saved point estimates and percentile endpoints. Maximum absolute differences across B03–B05 were **1.0e−15 for point estimates** and **6.5e−16 for interval endpoints**. The official evaluator CLI independently agreed to its displayed precision on objective, ranking, cold-start ranking and decision score for all nine candidate/batch combinations.

E011 saved aggregate JSON rather than aligned prediction banks or exact draws. E012 reconstructed frozen predictions from the same official data and existing model code, wrote local item-keyed analysis CSVs, reopened them with round-trip float parsing, and compared its independently scored draws against those E011 aggregates. This establishes computational agreement with the saved reports. It does not independently reimplement model training or recover the original unsaved artifacts.

## Point estimates

| Batch | Variant | Objective | Ranking | Cold rank | Decision | Log loss | Brier | ECE10 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B03 | E001 | .2427 | .4045 | .6052 | .0000 | 1.1597 | .6299 | .0867 |
| B03 | E002-C | .2688 | .4045 | .6052 | .0652 | 1.1597 | .6299 | .0867 |
| B03 | Category + merchant | .2500 | .4167 | .5960 | .0000 | 1.1393 | .6201 | .0571 |
| B04 | E001 | .2067 | .3446 | .4034 | .0000 | 1.1850 | .6521 | .1078 |
| B04 | E002-C | .2388 | .3446 | .4034 | .0802 | 1.1850 | .6521 | .1078 |
| B04 | Category + merchant | .2225 | .3567 | .4858 | .0212 | 1.1442 | .6315 | .0826 |
| B05 | E001 | .2834 | .3710 | .4349 | .1518 | 1.1344 | .6227 | .0707 |
| B05 | E002-C | .2900 | .3710 | .4349 | .1685 | 1.1344 | .6227 | .0707 |
| B05 | Category + merchant | .3138 | .4028 | .4935 | .1804 | 1.1120 | .6116 | .0473 |

E002-C shares E001 probabilities and ranking by construction. Category + merchant improves log loss, Brier and fixed-bin top-label ECE in every historical cohort. ECE10 summarizes top-label calibration and does not establish calibration for every tier.

## Resampling audit

- **Pairing and cluster units.** Predictions are aligned on the same unique item IDs. Each draw samples all rows for a shop, with replacement within cold and seen strata. All candidates use exactly the same rows and multiplicities. Shop counts are fixed by stratum and item mass is allowed to vary. Four B05 shops spanned multiple categories and were kept intact. The point check matched the official training-shop cold-start definition on these cohorts.
- **Ranking and ties.** NDCG@100, the random anchor, groups below 20 merged into the small-category pool, and the 20% pooled cold-start component are recomputed for each sampled cohort. The independent array sorter breaks score ties by original item ID. Repeated copies of the same item have the same gain, so their internal order cannot change DCG. This agrees with E011's unique occurrence suffixes for the package's fixed-width IDs. Exact score ties are material. B05 E001 had 685 excess rows over unique ranking scores.
- **Economic score and intervals.** The fulfillment floor and outcome-wise oracle anchors are recalculated on each draw, with the official zero clip and 60/40 ranking/decision weighting. For 999 draws at seed 11011, E012 took the 2.5th and 97.5th percentiles of paired differences. The saved replicate counts agree. These are pointwise conditional percentile intervals, with no family-wise adjustment.
- **Remaining weakness.** A bootstrap copy can occupy multiple positions in a top-100 list. The duplicate is valid for this empirical resampling scheme, but the resulting ranking population differs from an operational list of distinct products. The hard cutoff, regrouping near 20 rows, and economic floor create discontinuities. The intervals condition on fitted models, the observed cohorts and exchangeable shops within strata. They do not account for common batch shocks, uncertainty in model fitting or selection on previously viewed batches.

## Robustness to deleting shops

To check sensitivity without duplicate items, E012 separately drew 999 subsets retaining 80% of shops per cold/seen stratum, without replacement. All rows from each selected shop stayed together. These central ranges describe the deletion exercise and have no confidence-interval interpretation for the full-cohort effect.

| Batch | Challenger − primary objective | E011 paired 95% interval | E012 80% subset range |
|---|---:|---|---|
| B03 | −.0187 | [−.0561, +.0216] | [−.0452, +.0010] |
| B04 | −.0163 | [−.0519, +.0307] | [−.0351, +.0170] |
| B05 | +.0238 | [−.0187, +.0559] | [−.0011, +.0352] |

Cold-start ranking deltas for challenger versus primary were −.0092, +.0824 and +.0586. Each full-cluster interval included zero. The B04 deletion range was [+0.0065, +0.0616], while B03 and B05 deletion ranges crossed zero. For Women Apparel, the point differences were −.0475, −.0189 and +.0202. The B03 deletion range was [−.0701, −.0037], while its full-cluster interval crossed zero. Home & Living B04 favored the challenger by +.1321, but its full-cluster interval [−.0129, +.2703] also crossed zero. Beauty & Health had a B03 point delta of −.1010 with full-cluster interval [−.1843, +.0973]. The category examples and aggregate comparisons support retaining both candidates. They do not support a stable category-specific routing rule.

## Freeze and prospective boundary

Keep **E002-C provisional primary** by the E011 retrospective rule of equal-batch mean official objective (.2659), and keep **regularized category + merchant challenger** (.2621). The primary uses the E001 probability rank and flips the business floor when the E002-C intervention estimate exceeds 0.75. The challenger uses strictly earlier Bayesian category/merchant evidence, 15 leaves, minimum 100 child samples, L1 1 and L2 10, and the unchanged expected-cost policy. Keep E001 as reference. Use the existing E011 candidate runner and freeze both variants before any future outcomes are available. A genuinely prospective comparison requires an untouched cohort and predeclared metrics and collection rules. B03–B05 were previously examined. E012 did not read B06 outcomes or tune against B06.

## Human evaluation and Copilot quality

Nine deterministic cases passed checks for category relevance, endpoint provenance, arithmetic consistency, freshness, future timestamps, missing evidence, contradictions, abstention and whether the explanation named the deciding claim and status. They verify expected behavior on the fixtures and do not estimate participant-perceived explanation quality. The supported external macro source, FRED/BLS, remains separate from buyer attestations. Provider and timing checks address provenance of retrieved macro evidence. Buyer statements remain assertions requiring independent human review of the cited artifact.

The reviewer queue exposes external observations and buyer assertions separately, with original claim verification metadata. Turn and adjudication records together retain the initial recommendation, question/challenge, introduced evidence, source-verification result, revised recommendation, participant usefulness assessment and reviewer rationale. E011's explicit confirmation requirement stays in place. E012 fixes reversal accounting so a later superseding review can withdraw reversal credit without erasing prior review records. The operator must still verify genuineness and review the underlying source. **0/20 genuine interactions and 0/5 genuine reversals** were recorded.

## Reproduction

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe -B -m evaluation.e012_replication --package $package --out logs/e012-repeat
.venv/Scripts/python.exe -B -m evaluation.e012_official_check --package $package --artifacts logs/e012-repeat
.venv/Scripts/python.exe -B -m evaluation.e012_copilot
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

Omit the package option in the replication runner to rescore an existing E012 item-keyed bank without fitting again. Native scorer reports, aggregate JSON and restricted local bank CSVs are under ignored logs/e012-audit. All 13 automated tests passed. Use the E011 commands for frozen submission generation and the Copilot guide for genuine participant collection.
