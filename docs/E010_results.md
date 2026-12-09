# E010 end-to-end validation

## Browser

Playwright 1.51.0 drove installed Microsoft Edge 158.0.4370.45. The test loaded the scored public catalog, verified descending ranking across the first page boundary, searched H-000114, inspected its score, used natural-language explanation and size-chart challenge, exercised allow → abstain → reject, added an opposing assertion to restore abstention, inspected both graph edges, and recorded an override while the model assessment stayed abstain. It reopened the audit journal and checked the reversal and override. The browser runner writes a screenshot on failure, three screenshots on success, trace.zip and result.json under ignored logs/e010-edge.

Reproduce with the E009 public artifacts and the optional QA-only dependencies:

```powershell
.venv/Scripts/python.exe -m pip install --target logs/e010-browser-deps playwright==1.51.0 pyee==12.1.1 greenlet==3.5.6 typing-extensions==4.16.0
$env:PYTHONPATH = (Resolve-Path logs/e010-browser-deps).Path
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe -B -m evaluation.e010_browser --package $package --predictions logs/e009-demo/submission.csv --details logs/e009-demo/details.json
.venv/Scripts/python.exe -B -m evaluation.e010_prediction --package $package --out logs/e010-prediction-new
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

## Prediction replay

Each historical slice used only earlier batches to fit and wrote all five submissions before creating the evaluator truth file. Same-batch shop and trend snapshots follow the organizer's availability rules. The official evaluator scored each artifact with its corresponding training-shop population. The baseline reconstructs the official category tier prior, expected-cost policy and four-decimal submission scores. Its B05 outcome matches the previously executed official baseline script. E002-C uses the unchanged 0.75 intervention threshold and E001 ranking. E006-I uses the existing regularization settings and category/merchant feature subset. The Bayesian variant and matched structured control use ordinary expected-cost decisions.

| Cohort | Variant | Ranking | Cold start | Decision increment | Objective | Log loss |
|---|---|---:|---:|---:|---:|---:|
| B03 | Official baseline | .0900 | .2326 | .0000 | .0540 | 1.3097 |
| B03 | E001 | .4045 | .6052 | .0000 | .2427 | 1.1597 |
| B03 | E002-C policy | .4045 | .6052 | .0652 | .2688 | 1.1597 |
| B03 | Structured regularized | .3759 | .5709 | .0269 | .2363 | 1.1446 |
| B03 | Category + merchant regularized | .4167 | .5960 | .0000 | .2500 | 1.1393 |
| B04 | Official baseline | .0127 | .3113 | .0000 | .0076 | 1.2727 |
| B04 | E001 | .3446 | .4034 | .0000 | .2067 | 1.1850 |
| B04 | E002-C policy | .3446 | .4034 | .0802 | .2388 | 1.1850 |
| B04 | Structured regularized | .3609 | .4495 | .0000 | .2165 | 1.1629 |
| B04 | Category + merchant regularized | .3567 | .4858 | .0212 | .2225 | 1.1442 |
| B05 | Official baseline | .0370 | .2152 | .0000 | .0222 | 1.3010 |
| B05 | E001 | .3710 | .4349 | .1518 | .2834 | 1.1344 |
| B05 | E002-C policy | .3710 | .4349 | .1685 | .2900 | 1.1344 |
| B05 | Structured regularized | .3882 | .4909 | .1714 | .3015 | 1.1217 |
| B05 | Category + merchant regularized | .4028 | .4935 | .1804 | .3138 | 1.1120 |

B03, B04 and B05 had 3,584, 3,061 and 4,321 target rows, including 1,096, 745 and 1,020 cold-start items. E002-C led the tested objective scores on B03 and B04. The regularized category/merchant variant led B05 and had the lowest log loss and multiclass Brier score on each batch. B05 average economic loss ranged from 1.2504 for category/merchant to 1.6362 for the baseline.

The category prior had the lowest 10-bin top-label ECE across all three batches (.0133, .0258, .0243). Category/merchant ECE was .0571, .0826, .0473, versus E001's .0867, .1078, .0707. B05 Brier scores were .6873 baseline, .6227 E001, .6156 regularized structured and .6116 category/merchant. ECE covers top-label calibration only and is bin-dependent. E002-C reuses E001 probabilities.

B05 category adjusted NDCG examples from the official reports:

| Category | Rows | E001 | Category + merchant regularized |
|---|---:|---:|---:|
| Women Apparel | 1,473 | .5937 | .6139 |
| Home & Living | 498 | .2397 | .2452 |
| Beauty & Health | 311 | .3628 | .3740 |
| Sports & Outdoor | 87 | .3440 | .4907 |
| Shoes | 70 | .1814 | .3157 |

Full group tables and calibration records are under ignored logs/e010-prediction. The comparisons are descriptive historical replays. B03 and B04 were used for earlier development and B05 had already been examined. The study compares selected established variants and does not establish significance, untouched generalization or a best submission. B06 was used solely for format and deterministic-output checks.

## Copilot and engineering audit

- The browser and unit fixtures exercised claim relevance, contradictory and unsupported assertions, insufficient-evidence abstention, and a recommendation reversal after adding a scoped finding. Source and timestamp checks rejected wrong endpoints, wrong categories, stale and future data, and inconsistent quoted changes. Buyer assertions exercise behavior and require human artifact verification.
- Simulated interrupted HTTP reads exposed an uncaught provider exception. Partial responses now become unavailable evidence and an active price cap causes abstention. A transient Windows cross-origin request disconnect exposed an unread bounded request body. The handler now consumes that body before returning 403.
- The HTTP and journal checks cover origin rejection, digest tampering, fixture isolation and the independence of overrides. The read-only predictor input path excludes interaction data and overrides. Bounded JSON, loopback binding and host checks are appropriate for the local demo. The service has no production identity or concurrency guarantees. Journal integrity is local and provides no external signature or truncation proof.
- Generic review previously credited a reversal automatically. Review now requires separate explicit confirmation and a record containing the initial assessment, challenge, evidence, revised decision and rationale. The reviewer queue is read-only. Genuine counts remain 0/20 and 0/5.

The final Edge rerun passed after the API and journal fixes. Local evidence is in logs/e010-edge/677aaa270e. The official public validator passed for all 3,000 rows, and two E010 E001 runs were byte-identical.
