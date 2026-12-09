# Final model card

## Selection

E002-C remains the provisional primary. Its historical equal-batch objective led the E011 frozen comparison. E014's ranking hybrid led on historical point estimates, with economics exactly equal to E002-C. Its paired objective intervals versus E002-C included zero in every cohort. Promote neither the hybrid nor uncertainty gates from these previously examined cohorts. Keep the challenger for a genuinely prospective evaluation.

| Candidate | B03 | B04 | B05 | Mean official objective |
|---|---:|---:|---:|---:|
| E001 | .2427 | .2067 | .2834 | .2443 |
| E002-C provisional primary | .2688 | .2388 | .2900 | .2659 |
| Regularized Category + Merchant | .2500 | .2225 | .3138 | .2621 |
| E014 ranking hybrid | .2761 | .2461 | .3091 | .2771 |
| E014 matched evidence decision learner | .2548 | .2343 | .3094 | .2662 |

E014 ranking hybrid objective differences versus E002-C were +.0074 [−.0275, +.0344], +.0073 [−.0269, +.0380], and +.0190 [−.0093, +.0414]. These pointwise 95% intervals are conditional on fitted models and historical shops and are unadjusted for multiplicity. The datasets cannot establish prospective gains. B06 has no local outcomes and was only used for format and reproducibility checks. E002-C shares E001's weaker historical probability metrics relative to the regularized challenger. It also depends on the stability of the official cost matrix and the fulfillment floor.

## Implementation

The official entry point is predict.py. It fits a LightGBM multiclass model using structured listing data with exact-batch shop and category features, then emits normalized expected tier gain (15, 7, 3, 1, 0 divided by 15). The separate LightGBM regression learns the cost saved by swapping the official fulfillment floor decision, using the supplied cost matrix and only earlier labels. It swaps when predicted benefit strictly exceeds 0.75. The floor approves fully managed listings and uses the organizer's attribute-row proxy when fulfillment mode is absent. When both values are unavailable, the release uses approval as the fallback.

Both learners use 300 estimators, learning rate 0.04, 31 leaves, depth 6, minimum child samples 50, L1 0.5, L2 2, random state 42, one worker and deterministic column-wise training. Classification is five-class multiclass and regression uses LightGBM's default squared-error regression. Optional structured features remain missing; explicitly provided malformed or duplicate join keys still fail. The official CSV is UTF-8 item_id,score,decision. No network calls, pre-trained weights or Copilot inputs enter prediction. The optional dashboard sidecar includes tier probabilities, model identity/configuration, training cutoff and exact submission SHA-256.

Run the commands in [Python compatibility](PYTHON_COMPATIBILITY.md) and the [integration guide](INTEGRATION_GUIDE.md). E001 remains available as --variant e001. E011 frozen challengers remain available through evaluation.e011_candidate. E014 remains an experiment.
