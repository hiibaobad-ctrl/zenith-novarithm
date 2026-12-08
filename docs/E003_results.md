# E003 - Objective-specialized ranking

| Method | B03 | B04 | Mean |
|---|---:|---:|---:|
| Multiclass expected gain | 0.4045 | 0.3446 | 0.3745 |
| Direct gain regression | 0.3334 | 0.3856 | 0.3595 |
| LambdaMART | 0.3483 | 0.3680 | 0.3581 |

Multiclass remains the strongest overall reference.
Regression achieved the highest mean cold-start score.
No consistent ranking advantage from LambdaMART.
Runtime: 12.52 seconds.

## Research decision

Retain multiclass expected gain as reference.
Do not integrate LambdaMART by default.
Investigate complementary evidence before adding complexity.

## Limitations

Two development folds.
Local ranking evaluator equivalence pending.
No statistical significance established.
