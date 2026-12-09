# NOVARITHM agent instructions

Team ZENITH is building the O1 Prediction Engine and a separate AI Selection Copilot. The research question is whether adaptive evidence granularity and reliability-aware integration improve ranking and economic decisions under incomplete, heterogeneous and uncertain evidence. Prioritize reproducible comparisons and a working Copilot.

## Working rules

Inspect before editing. Preserve all uncommitted research, use the existing virtual environment, and never run destructive Git commands or commit or push without approval. Keep official inputs read-only. Keep raw data, predictions, banks, logs containing case data and derived labels out of Git. Record exact versions, add automated tests and synchronize documentation with observed results.

Use chronological splits and strictly earlier label references for learned evidence. Keep validation and test labels out of training and tuning. Any historical development tuning must use an explicitly designated development window, and its results cannot serve as independent validation. Score frozen candidates with the official evaluator and compare to the official baseline on identical rows. Audit overlap, provenance and availability before using human reviews. Post-decision fields, notes and outcomes are diagnostic only. Report negative or mixed results, quantify uncertainty, and avoid significance or victory claims without evidence.

## Verified starting state

- HEAD a0f92fe. No tracked edits at intake. Untracked work comprises E006A/B/D/E/F/G/H/I, E007B/C/D and novarithm/models/experts.py. Preserve it. No standalone E006C or E007A script was found.
- E000 provides a schema audit. E001 is the current structured LightGBM submission path. E002–E005 cover economic policy, specialized ranking, text and Bayesian evidence. Results docs stop at E005. E006 adds expert banks, fusion and Bayesian controls. E007 contains human evidence diagnostics. No runnable Copilot or automated tests existed at intake.
- Python 3.11.9. Installed versions: numpy 1.26.4, pandas 2.2.3, scipy 1.13.1, scikit-learn 1.5.2, lightgbm 4.5.0, xgboost 2.1.4, cloudpickle 3.1.3, joblib 1.6.0, python-dateutil 4.0.0, pytz 2026.6, threadpoolctl 3.8.0, tzdata 2026.6, pip 26.3 and setuptools 65.5.0. pytest is absent.
- The official package is under the sibling NOVARITHM_O1 directory. Its README, evaluator, predictor template, validator, baseline, dictionary and manifest govern the interfaces. Use the official local-data builder for a chronological holdout. B05 is the default holdout, B06 is public and unlabeled locally, and B07 is hidden. Prior B05 experiments already examined results. Treat B05 as a historical replay.
- Submission uses predict.py --data-dir PATH --out FILE and UTF-8 item_id,score,decision with full unique coverage, finite scores in [0,1] and the two official decisions. The offline CPU runner requires deterministic output, at most 10 minutes and 8 GB. The score weights adjusted ranking 60% and decision improvement above the fulfillment floor 40%. Use the split's own training shops for cold-start.
- Current structured joins use exact listing batches. Audit snapshot provenance and strictly earlier Bayesian references independently. Some E006 scripts hard-code machine paths, and prediction bank NPZ files need explicit Git protection. Prior experiment metrics and reported effects are exploratory. No statistical significance has been established.

## Copilot

Provide interactive triage, follow-ups, reason-coded overrides and a durable decision history. Ground claims in the supplied main rows, attributes, baseline attributions, audit reasons and clearly scoped human review examples. Retrieve permitted macro evidence using category, style, scenario or market queries. Keep item identifiers and product outcomes out of external searches. Respect source access rules. Keep external evidence out of main-track prediction. Record query, source, excerpt, event and retrieval times, temporal rationale and claim edge. Show conflicting or stale evidence, uncertainty, abstentions and the recommendation without external evidence.

Deliver a runnable demo, one-page product brief, logs of at least 20 real interactions including at least five disagreement follow-ups overturning a recommendation, AI use and data compliance statement, and a process record including a falsified hypothesis. Never fabricate interactions.

See docs/ROADMAP.md for priority and completion criteria.
