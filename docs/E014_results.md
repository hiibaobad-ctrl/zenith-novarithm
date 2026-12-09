# E014 joint ranking and economic intelligence

## Protocol

B03, B04 and B05 are separate rolling-origin historical replays. Each fit sees strictly earlier labeled batches. The target frame is stripped of tier before feature generation and prediction. Same-batch official shop and category snapshots follow organizer availability conventions. No B06 rows or labels are needed. These three cohorts have already informed earlier development and cannot provide independent prospective evidence.

The study keeps E001, frozen E002-C and frozen regularized Category + Merchant unchanged. The ranking hybrid pairs the challenger rank with exactly the E002-C decisions. The matched hybrid pairs the same rank with a policy-benefit regressor trained on structured plus category/merchant evidence. Its regularized structured control uses the same learner, settings and threshold with structured features alone. This isolates the incremental role of Bayesian features in the decision learner.

The regression target is cost under the official fulfillment floor minus cost under its opposite decision, using the official tier cost matrix. Intervention requires predicted benefit strictly greater than 0.75. The global conservative control raises the threshold to 1.25. The adaptive guard raises it to 1.25 only when fewer than three earlier labeled merchant items exist, normalized predictive entropy exceeds 0.8, or the two frozen probability models disagree on expected approval advantage by more than one cost unit. Three single-signal guards isolate the signals. These are fixed exploratory rules with no target-label fitting or quantile selection.

Expected decision costs use the same Category + Merchant posterior for all policies so differences reflect decisions, with realized costs serving as the outcome check. A missed opportunity is a rejected S or A item. A harmful approval is an approved item whose official allow cost exceeds reject cost. Beneficial and harmful overrides compare realized losses against the floor. Cold means no earlier training shop history. Sparse and established mean one or two and at least three earlier labeled items, respectively.

Point results are checked against the official evaluator's ranking, cold-start and economic scoring functions. For each batch, 999 paired whole-shop replicates are drawn with replacement within cold and seen strata (seed 14014). Ranking ties retain original item-ID order, group merging and score anchors are recomputed, and every policy uses identical draws. Percentile intervals are pointwise, conditional on fitted models and the observed cohorts. Replicated top-K items, threshold clipping, multiplicity and retrospective model selection limit inference. Runtime includes a shared frozen prediction bank, the two additional learner fits and the full audit. Model runtimes are local wall time and include shared computations.

## Reproduction

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe -B -m evaluation.e014_joint --package $package --out logs/e014-repeat --repetitions 999
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

The run writes aggregate JSON under ignored logs. The frozen primary, backend APIs, frontend and competition files remain unchanged.

## Results

| Policy | B03 objective | B04 objective | B05 objective | Equal-batch mean |
|---|---:|---:|---:|---:|
| e001 | 0.2427 | 0.2067 | 0.2834 | 0.2443 |
| e002c | 0.2688 | 0.2388 | 0.2900 | 0.2659 |
| category-merchant | 0.2500 | 0.2225 | 0.3138 | 0.2621 |
| ranking-hybrid | 0.2761 | 0.2461 | 0.3091 | 0.2771 |
| matched-structured | 0.2637 | 0.2308 | 0.3047 | 0.2664 |
| matched-hybrid | 0.2548 | 0.2343 | 0.3094 | 0.2662 |
| fixed-conservative | 0.2667 | 0.2225 | 0.2892 | 0.2594 |
| adaptive-conservative | 0.2558 | 0.2244 | 0.3064 | 0.2622 |
| fulfillment-floor | 0.2500 | 0.2140 | 0.2417 | 0.2352 |
| guard-support | 0.2558 | 0.2289 | 0.3080 | 0.2642 |
| guard-entropy | 0.2535 | 0.2314 | 0.3062 | 0.2637 |
| guard-disagreement | 0.2543 | 0.2234 | 0.3078 | 0.2618 |

The ranking-only hybrid leads on the equal-batch mean. The objective gains over E002-C are entirely attributable to ranking because both use identical decisions. Category + Merchant expected-cost decisions lead B05. The matched hybrid has a lower mean objective than the ranking-only hybrid and offers no consistent gain over its regularized structured decision control.

| Batch | Policy | Stratified rank | Cold rank | Decision increment | Realized loss | Log loss | Brier | ECE10 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B03 | e001 | 0.3543 | 0.6052 | 0.0000 | 1.2854 | 1.1597 | 0.6299 | 0.0867 |
| B03 | e002c | 0.3543 | 0.6052 | 0.0652 | 1.2374 | 1.1597 | 0.6299 | 0.0867 |
| B03 | category-merchant | 0.3719 | 0.5960 | 0.0000 | 1.3008 | 1.1393 | 0.6201 | 0.0571 |
| B03 | ranking-hybrid | 0.3719 | 0.5960 | 0.0652 | 1.2374 | 1.1393 | 0.6201 | 0.0571 |
| B03 | matched-structured | 0.3719 | 0.5960 | 0.0342 | 1.2586 | 1.1393 | 0.6201 | 0.0571 |
| B03 | matched-hybrid | 0.3719 | 0.5960 | 0.0118 | 1.2740 | 1.1393 | 0.6201 | 0.0571 |
| B03 | fixed-conservative | 0.3719 | 0.5960 | 0.0415 | 1.2536 | 1.1393 | 0.6201 | 0.0571 |
| B03 | adaptive-conservative | 0.3719 | 0.5960 | 0.0143 | 1.2723 | 1.1393 | 0.6201 | 0.0571 |
| B04 | e001 | 0.3299 | 0.4034 | 0.0000 | 1.3603 | 1.1850 | 0.6521 | 0.1078 |
| B04 | e002c | 0.3299 | 0.4034 | 0.0802 | 1.2953 | 1.1850 | 0.6521 | 0.1078 |
| B04 | category-merchant | 0.3244 | 0.4858 | 0.0212 | 1.3398 | 1.1442 | 0.6315 | 0.0826 |
| B04 | ranking-hybrid | 0.3244 | 0.4858 | 0.0802 | 1.2953 | 1.1442 | 0.6315 | 0.0826 |
| B04 | matched-structured | 0.3244 | 0.4858 | 0.0421 | 1.3241 | 1.1442 | 0.6315 | 0.0826 |
| B04 | matched-hybrid | 0.3244 | 0.4858 | 0.0507 | 1.3175 | 1.1442 | 0.6315 | 0.0826 |
| B04 | fixed-conservative | 0.3244 | 0.4858 | 0.0212 | 1.3398 | 1.1442 | 0.6315 | 0.0826 |
| B04 | adaptive-conservative | 0.3244 | 0.4858 | 0.0260 | 1.3362 | 1.1442 | 0.6315 | 0.0826 |
| B05 | e001 | 0.3551 | 0.4349 | 0.1518 | 1.2733 | 1.1344 | 0.6227 | 0.0707 |
| B05 | e002c | 0.3551 | 0.4349 | 0.1685 | 1.2599 | 1.1344 | 0.6227 | 0.0707 |
| B05 | category-merchant | 0.3801 | 0.4935 | 0.1804 | 1.2504 | 1.1120 | 0.6116 | 0.0473 |
| B05 | ranking-hybrid | 0.3801 | 0.4935 | 0.1685 | 1.2599 | 1.1120 | 0.6116 | 0.0473 |
| B05 | matched-structured | 0.3801 | 0.4935 | 0.1576 | 1.2687 | 1.1120 | 0.6116 | 0.0473 |
| B05 | matched-hybrid | 0.3801 | 0.4935 | 0.1694 | 1.2592 | 1.1120 | 0.6116 | 0.0473 |
| B05 | fixed-conservative | 0.3801 | 0.4935 | 0.1187 | 1.2999 | 1.1120 | 0.6116 | 0.0473 |
| B05 | adaptive-conservative | 0.3801 | 0.4935 | 0.1619 | 1.2652 | 1.1120 | 0.6116 | 0.0473 |

### Paired differences

| Batch | Contrast | Objective difference (95% interval) | Loss difference (95% interval) |
|---|---|---|---|
| B03 | ranking-hybrid - e002c | +0.0074 [-0.0275, +0.0344] | +0.0000 [+0.0000, +0.0000] |
| B03 | ranking-hybrid - category-merchant | +0.0261 [-0.0053, +0.0442] | -0.0633 [-0.1348, +0.0088] |
| B03 | matched-hybrid - matched-structured | -0.0090 [-0.0253, +0.0050] | +0.0153 [-0.0145, +0.0465] |
| B03 | adaptive-conservative - fixed-conservative | -0.0109 [-0.0211, +0.0027] | +0.0187 [-0.0048, +0.0456] |
| B03 | adaptive-conservative - matched-hybrid | +0.0010 [-0.0081, +0.0098] | -0.0017 [-0.0204, +0.0148] |
| B04 | ranking-hybrid - e002c | +0.0073 [-0.0269, +0.0380] | +0.0000 [+0.0000, +0.0000] |
| B04 | ranking-hybrid - category-merchant | +0.0236 [-0.0070, +0.0436] | -0.0444 [-0.1072, +0.0148] |
| B04 | matched-hybrid - matched-structured | +0.0035 [-0.0124, +0.0204] | -0.0065 [-0.0398, +0.0255] |
| B04 | adaptive-conservative - fixed-conservative | +0.0019 [-0.0107, +0.0166] | -0.0036 [-0.0314, +0.0251] |
| B04 | adaptive-conservative - matched-hybrid | -0.0099 [-0.0245, +0.0041] | +0.0186 [-0.0088, +0.0485] |
| B05 | ranking-hybrid - e002c | +0.0190 [-0.0093, +0.0414] | +0.0000 [+0.0000, +0.0000] |
| B05 | ranking-hybrid - category-merchant | -0.0047 [-0.0304, +0.0217] | +0.0095 [-0.0417, +0.0628] |
| B05 | matched-hybrid - matched-structured | +0.0047 [-0.0049, +0.0162] | -0.0095 [-0.0326, +0.0094] |
| B05 | adaptive-conservative - fixed-conservative | +0.0173 [+0.0062, +0.0308] | -0.0347 [-0.0640, -0.0124] |
| B05 | adaptive-conservative - matched-hybrid | -0.0030 [-0.0097, +0.0034] | +0.0060 [-0.0069, +0.0198] |

All metrics and their matched intervals, including ranking, calibration and each single-signal guard, are saved in logs/e014-final/B03.json through B05.json.

### Economic behavior

| Batch | Policy | Expected cost | Missed S/A | Harmful approvals | Beneficial / harmful / neutral overrides | Cold / sparse / established realized loss |
|---|---|---:|---:|---:|---|---|
| B03 | e001 | 1.2440 | 137 | 410 | 279 / 139 / 332 | 0.7938 / 1.3354 / 1.6386 |
| B03 | e002c | 1.2805 | 75 | 545 | 113 / 46 / 116 | 0.8613 / 1.2203 / 1.5530 |
| B03 | category-merchant | 1.2170 | 141 | 420 | 255 / 129 / 281 | 0.8558 / 1.3140 / 1.6467 |
| B03 | matched-structured | 1.2754 | 82 | 549 | 117 / 61 / 133 | 0.8558 / 1.2364 / 1.5999 |
| B03 | matched-hybrid | 1.2869 | 78 | 578 | 85 / 54 / 89 | 0.8485 / 1.2266 / 1.6540 |
| B03 | fixed-conservative | 1.3033 | 58 | 612 | 45 / 28 / 48 | 0.8495 / 1.2203 / 1.6050 |
| B03 | adaptive-conservative | 1.2920 | 75 | 585 | 72 / 45 / 73 | 0.8495 / 1.2203 / 1.6540 |
| B04 | e001 | 1.2871 | 124 | 414 | 269 / 127 / 245 | 0.6711 / 1.2919 / 1.7296 |
| B04 | e002c | 1.3221 | 56 | 543 | 129 / 48 / 103 | 0.6631 / 1.1793 / 1.6612 |
| B04 | category-merchant | 1.2598 | 113 | 426 | 257 / 116 / 222 | 0.6913 / 1.2907 / 1.6795 |
| B04 | matched-structured | 1.3360 | 61 | 560 | 105 / 46 / 89 | 0.6832 / 1.2292 / 1.6834 |
| B04 | matched-hybrid | 1.3250 | 61 | 550 | 120 / 51 / 82 | 0.6671 / 1.2330 / 1.6762 |
| B04 | fixed-conservative | 1.3610 | 48 | 608 | 46 / 22 / 36 | 0.6698 / 1.2702 / 1.7003 |
| B04 | adaptive-conservative | 1.3385 | 63 | 563 | 94 / 40 / 73 | 0.6698 / 1.2702 / 1.6932 |
| B05 | e001 | 1.2726 | 162 | 526 | 416 / 141 / 365 | 0.6529 / 1.0879 / 1.6238 |
| B05 | e002c | 1.3141 | 77 | 744 | 181 / 39 / 129 | 0.6843 / 0.9877 / 1.6272 |
| B05 | category-merchant | 1.2478 | 148 | 533 | 413 / 131 / 351 | 0.6490 / 1.0828 / 1.5850 |
| B05 | matched-structured | 1.3235 | 72 | 769 | 154 / 32 / 102 | 0.6941 / 1.0378 / 1.6182 |
| B05 | matched-hybrid | 1.3219 | 70 | 763 | 162 / 32 / 97 | 0.6784 / 1.0378 / 1.6074 |
| B05 | fixed-conservative | 1.3468 | 71 | 816 | 95 / 19 / 52 | 0.6980 / 1.0297 / 1.6780 |
| B05 | adaptive-conservative | 1.3267 | 72 | 765 | 155 / 29 / 89 | 0.6980 / 1.0297 / 1.6134 |

The ranking hybrid's economic counts exactly match E002-C. The raw expected-cost policy can minimize cost under its own probability model without winning on realized decisions. In B05 the matched hybrid missed seven fewer S/A opportunities (70 versus 77), with 19 more harmful approvals (763 versus 744) and nearly identical realized cost (1.2592 versus 1.2599). Its sparse-shop cost worsened to 1.0378 from 0.9877. The guard reduces some floor flips, but the existing floor itself may approve harmful items, so fewer interventions need not reduce harmful approvals.

### Reliability and runtime

| Batch | Low support / high entropy / disagreement flags | Shared frozen bank (s) | Additional structured / Bayesian learner (s) | End-to-end with 999 draws (s) |
|---|---|---:|---|---:|
| B03 | 2217 / 198 / 391 | 30.5 | 1.2 / 1.6 | 57.0 |
| B04 | 1526 / 188 / 289 | 41.1 | 1.4 / 1.9 | 71.9 |
| B05 | 1998 / 374 / 486 | 46.8 | 2.1 / 2.8 | 100.5 |

Guard flags overlap. Policy gating improves B05 relative to the blanket 1.25 threshold, but lowers the objective versus unguarded matched policy in B05 and B04. No individual signal policy outperforms the unguarded matched learner consistently. The adaptive guard adds no new fit, but its decision complexity is unsupported by these comparisons.

## Decision

**Retain frozen E002-C as primary.** Preserve the E011 challenger and advance the ranking-only hybrid (mean 0.2771 versus 0.2659, gain +0.0112) to an untouched prospective comparison. It improves the point objective on all three batches, but all its paired objective intervals versus primary include zero. Its B05 point objective also trails the existing challenger. Do not promote either new decision learner or either conservative policy from this evidence. All 16 automated tests passed. The optimized bootstrap reused identical ranking computations across policies and reproduced the earlier direct B03 implementation exactly for shared point estimates and interval endpoints.
