# E004 - Product attribute intelligence

| Method | Mean ranking | Mean log loss |
|---|---:|---:|
| Structured | 0.3745 | 1.1723 |
| Integrated SVD | 0.3369 | 1.1761 |
| Available-text fusion | 0.3722 | 1.1446 |

## Findings

Fixed text fusion reduced log loss by approximately 2.36%,
but did not improve mean ranking.

Integrated SVD underperformed the structured reference.

Retain text specialist for possible evidence-adaptive fusion.
Do not integrate SVD features into the default model.

## Limitations

Two chronological development folds.
Text availability is confounded with fulfillment mode.
Lower log loss does not independently establish calibration.
Fusion weight and SVD dimensions were not optimized.

Runtime: 27.43 seconds.
