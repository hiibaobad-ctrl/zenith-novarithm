# E005 - Hierarchical Bayesian evidence transfer

| Method | Rank | Cold rank | Log loss | Decision cost |
|---|---:|---:|---:|---:|
| Structured | 0.3745 | 0.5043 | 1.1723 | 1.3229 |
| Structured + Bayes | 0.3675 | 0.5248 | 1.1643 | 1.3414 |

## Findings

Bayesian evidence improved mean cold-start ranking
by approximately 4.07%.

Overall ranking declined by approximately 1.87%.

Log loss improved by approximately 0.68%.

Economic decision cost increased by approximately 1.40%.

Do not replace the structured reference with the
Bayesian-augmented model.

Retain Bayesian predictions as a candidate evidence channel.

## Limitations

Two chronological development folds.
Fixed provisional prior strengths.
No statistical significance established.
Cold-start benefit not consistent across both folds.
Historical label maturity follows competition assumptions.
Empirical priors reuse overlapping historical populations.
This is hierarchical shrinkage, not a fully specified
independent hierarchical Bayesian generative model.

Runtime: 18.41 seconds.
