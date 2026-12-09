# Implementation roadmap

1. Reproduce the existing submission and official baseline on the same B05 rows using the official evaluator and validator. Verify the public submission contract and repeatability without scoring unlabeled data. Keep generated artifacts local. B05 replay measures historical performance and cannot independently confirm any choice informed by prior B05 results.
2. Build the separate Copilot vertical slice alongside prediction research. Connect official internal sources, controlled macro retrieval, claim-level provenance, contradiction and recency checks, and abstention. Add interactive reassessment, durable overrides and a replayable evidence graph. Test a full evaluator walkthrough and collect the real interaction record and required documents in AGENTS.md.
3. Add temporal and overlap regression tests before changing model selection. Mutate same/future labels and source rows, verify invariance, and audit human review item/shop overlap and field timing. Distinguish organizer label availability conventions from production outcome maturity. Parameterize machine-specific runs and capture input fingerprints, configurations and seeds.
4. Preregister rolling chronological comparisons across candidate families. Compare structured, matched regularization controls, Bayesian support strata, text, fixed and adaptive fusion, and economic intervention against official baselines. Include floor-relative loss, cold-start ranking, calibration and paired uncertainty with an explicit dependence unit. Treat small-batch estimates and multiple comparisons as limitations.
5. Freeze the submission policy and package after evidence review. Verify resource use, reproducibility and submission validation. Keep Copilot logs, tools and network dependencies outside the prediction runtime.

## First replay

From the repository root in PowerShell:

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe evaluation/replay.py --package $package
.venv/Scripts/python.exe evaluation/replay.py --package $package --mode public
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

The harness creates temporary local data with the official builder. The candidate reads B01–B04 training rows and 4,321 unlabeled B05 rows. The official baseline's fixed-filename entry point receives those same cohorts through staged aliases. The official evaluator receives the held-out truth only at scoring time in the replay workflow. All 17 manifest entries matched their listed size and SHA-256.

| B05 replay | Ranking component | Cold-start | Average loss | Decision increment | Objective |
|---|---:|---:|---:|---:|---:|
| Official category baseline | 0.0370 | 0.2152 | 1.6362 | 0.0000 | 0.0222 |
| Existing E001 predictor | 0.3710 | 0.4349 | 1.2733 | 0.1518 | 0.2834 |

The fulfillment floor loss was 1.3953. The candidate passed strict format validation for B05 and all 3,000 public B06 items. Two B06 runs returned byte-identical predictions on this machine. B06 has no local outcome score. The B05 comparison is descriptive and uses an already examined batch. Peak memory and organizer-runner parity remain unverified.

The first automated chronology regression passed. It verifies that same-batch and future tier changes leave B02 Bayesian features identical and that changing an earlier tier changes the result.

## Copilot implementation

The standalone CLI now supports product inspection, an allowlisted BLS category lookup, claim-level evidence, freshness checks, conflicting buyer attestations, buyer overrides and an append-only interaction log. All five scripted challenge paths reversed an initial recommendation in automated tests. Fixture turns are excluded from the human counters. See COPILOT.md for the rubric, walkthrough and collection protocol.

Remaining work includes live evidence and demo verification across the supported buyer workflows, 20 verified real interactions with at least five justified reversals, observation-specific publication dates, and a separate adjudication pass for the final evidence export. The current price-risk policy uses one source per category. It does not estimate demand or establish cross-source agreement.

Verification passed for four unit tests, five fixture reversal paths, a CLI smoke run with official public product data, and a live FRED footwear-series retrieval. The human interaction counter remains at zero.

## E008 milestone

Implemented typed evidence graphs, independent checks for scoped attestations and FRED observations, reliability levels, duplicate handling, manifest checks, listing-batch shop context, natural-language routing and a read-only commercial prediction adapter. The engine and experiment implementations were preserved. Seven automated tests pass, including five reversal paths, evidence conflict and abstention, missing and stale data, wrong category and source, future timestamps, deduplication, buyer overrides and prediction cutoff enforcement.

Remaining collection work is to adjudicate at least 20 genuine interactions with five justified reversals and assemble the evidence export. Broader external coverage, release-vintage provenance and independent artifact verification remain research limitations.

End-to-end B06 verification regenerated all 3,000 E001 predictions from B01–B05 and passed the official submission validator. For public item H-000114 the Copilot displayed the imported score 0.0230061424, while its independently assessed eligibility moved from allow to abstain to reject on a scripted size-chart challenge. The scripted buyer override was separately logged as allow. All six turns were fixtures and the real-interaction counter remained zero.

## E009 web milestone

Implemented the local product-selection workspace, optional engine tier export, digest-bound read-only bridge, interactive evidence review, separate overrides, and hash-chained human evaluation journal. Nine tests passed, including the loopback HTTP journey and tamper detection. A fresh public run produced 3,000 predictions, passed official validation, and matched the prior E008 CSV byte for byte. The competition review counters remain at zero. Human collection and adjudication remain open.

Edge rendered the dashboard and populated 3,000 ranked catalog rows through the API. The separate HTTP workflow selected H-000114 (tier D, rank 2,691, score 0.0230061424), exercised allow → abstain → reject, introduced opposing buyer evidence to trigger a conflict, and recorded a buyer allow override while the assessment remained abstain. These were rehearsal turns. Browser click automation was not performed.

## E010 validation

Playwright ran the buyer journey in installed Edge with six rehearsal turns, screenshots, a trace and zero browser script errors. Ten automated tests passed. E010 replayed five variants against the official evaluator on B03–B05. The regularized category/merchant variant reached 0.3138 objective and 1.1120 log loss on B05, while E002-C led B03 and B04 at 0.2688 and 0.2388. These are historical comparisons across previously examined cohorts. See [E010 results](E010_results.md) for cold start, calibration, category slices, security and outage checks, and reproducibility commands.

The reviewer queue and explicit reversal adjudication are ready. Remaining work is 20 genuine completed interactions and five genuine reversals, evidence export, and broader independent temporal validation. No B06 labels were used.

## E011 scientific validation

Ran 999 paired shop-cluster replicates separately on B03, B04 and B05 using the official ranking and decision functions. E002-C led the equal-batch objective average (.2659 versus .2621 for regularized category/merchant and .2443 for E001). It is frozen as primary for subsequent evaluation. The challenger improved log loss, Brier and top-label ECE relative to E001 and E002-C on each replay. Objective intervals did not separate the two frozen candidates. See [E011 results](E011_results.md) for all comparisons, uncertainty, configurations and reproduction.

The review workflow now records the human usefulness rating, their assessment and evidence verification status. Reversal credit requires verified evidence and explicit adjudication. The human target remains open at 0/20 interactions and 0/5 reversals. Priorities are real participant collection, untouched temporal validation when available, and final evidence export.

## E012 independent replication

The independent scorer reproduced E011's saved point values and paired percentile endpoints to floating-point precision. All nine candidate/batch scores agreed with official CLI output. Whole-shop deletion sensitivity retained the provisional E002-C primary and regularized category/merchant challenger without establishing a robust winner. See [E012 results](E012_results.md) for cohort metrics, uncertainty, top-K limitations and reproduction commands.

The nine-case Copilot fixture audit and all 13 tests passed. The reviewer queue separates source observations from buyer assertions, and later explicit adjudication can revoke reversal credit. Human collection remains 0/20 interactions and 0/5 reversals. Prospective validation still requires unseen outcomes and a protocol frozen before they are available.

## E014 joint ranking and economics

The ranking-only hybrid led the historical equal-batch objective (0.2771 versus E002-C 0.2659). Its economic decisions were identical to E002-C and all paired objective intervals versus primary included zero. Matched evidence inside the policy learner and conservative uncertainty guards showed mixed results. Retain E002-C as frozen primary and leave adaptive gates out of deployment. The hybrid merits a prospective test when an untouched labeled cohort becomes available.

See [E014 results](E014_results.md) for B03–B05 official metrics, economic decision and history strata, expected costs, paired intervals, runtime and reproduction. All 16 tests passed. No B06 data were used.

## E015 final release preparation

The release defaults to provisional E002-C, with E001 retained as an explicit option. E014's ranking hybrid remains an experimental candidate. The exact Python 3.9.6 verification, official validator, frontend compatibility gaps and repository audit are recorded in [E015 results](E015_results.md). Preserve the separate frontend, research and backend branches.
