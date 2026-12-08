# E002 - Direct economic decision learning

## Chronological evaluation

| Method | B03 loss | B04 loss | Mean loss |
|---|---:|---:|---:|
| Business floor | 1.2821 | 1.3558 | 1.3189 |
| Probability | 1.2854 | 1.3603 | 1.3229 |
| Direct regression | 1.2609 | 1.2979 | 1.2794 |
| Equal fusion | 1.2787 | 1.3234 | 1.3011 |

Direct regression:
- Mean decision score: 0.0539
- Relative loss reduction against floor: 2.99%
- Relative loss reduction against probability: 3.29%
- Best overall loss on both development folds.
- Runtime of complete experiment: 6.58 seconds.

## Limitations

Only two chronological development folds.
No B05 confirmation of direct regression yet.
Cold-start improvement is not consistent across both folds.
No statistical significance established.
Cost reduction represents competition-defined loss units,
not actual monetary savings.
