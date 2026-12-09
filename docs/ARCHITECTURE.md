# NOVARITHM architecture

| Component | Input | Output |
|---|---|---|
| Prediction Engine | Official chronological train and target files, listing features and cost matrix | Official submission CSV and optional local dashboard details |
| Copilot | Manifest-verified listing/shop rows, scoped buyer attestations and permitted macro observations | Eligibility, recommendation, typed claims and graph |
| Web workspace | Frozen artifacts and Copilot APIs | Public catalog, ranked discovery, per-session review and append-only evaluation records |

The optional details file uses schema version 1 with the submission byte SHA-256, latest training batch and item-keyed probabilities for S/A/B/C/D. The web adapter checks exact CSV coverage, matching digest/cutoff, normalized probabilities and reconstruction of the official expected-gain score. It displays the most probable tier and ranks eligible imported records by descending score with item ID as tie-breaker. An older CSV can supply scores without tier probabilities. The bridge rejects records whose target batch is at or before the supplied training cutoff. The web process never trains the model. Copilot chat, retrieval, review, overrides and evaluation records remain outside the training input path.

The standard-library HTTP server binds to loopback. GET /api/products supports search, category filtering and 15-item pages. POST /api/session returns a session token. POST /api/turn takes that token, item ID and action, and returns an assessed graph, commercial prediction, change reason, conversation, override list, and evaluation counts. Browser actions call the backend on each turn. Review state is isolated per session and listing, with durable events on disk. Closing or restarting the session clears the interactive state. Historical overrides remain in the journal.

The source-aware conversation uses bounded English intent matching and explicit controls. FRED queries transmit an allowlisted US category series ID. A market observation displays the source URL and observed and retrieved timestamps with independent verification. Buyer assertions carry an audit reference and timestamp and remain weak. External category price movements may inform an explicit CPI cap. They do not rank products or establish product demand. Publication dates remain unavailable in the download. Conflicts mean opposing verified-for-scope attestations for a check, and still require human examination of the referenced material.

Each server writes a single hash-chained JSONL journal. Record order, mode and digests are checked on reopening. Rehearsal and human collection have distinct defaults and cannot share a populated journal. Human mode records candidates. The operator must adjudicate genuine evidence and append review records before they count. Digests detect inconsistent edits but provide no external attestation, and a trusted operator could rewrite an entire chain. Keep one writer per log and stop the server for adjudication. This local tool has no managed authentication, multi-user deployment or cross-restart chat resumption.

## E011 validation boundaries

The historical evaluation runner keeps resampled shop-level outcome data in a separate analysis path. It calls the official scorer only after fixed predictions are produced from earlier batches. Reports are aggregate JSON and remain under ignored logs. The frozen candidate runner consumes organizer-shaped data and emits the same submission schema. It has no dependency on Copilot, the review journal or historical ground truth files.

Reviewer adjudication appends a verification event linked to an existing interaction sequence. It records an evidence-verification status, participant usefulness rating and assessment, and a separately confirmed reversal flag. Candidate reverse decisions are produced by the application. Competition credit requires human confirmation and verified evidence. Both the probe and all browser/test fixtures stay outside human counts.

## E012 independent audit boundary

The E012 analysis runner writes restricted item-keyed probability and outcome banks under ignored logs only after predictions are frozen. An independent NumPy scorer reloads those banks to reproduce E011 aggregates and run whole-shop deletion sensitivity. A separate check rebuilds organizer-shaped submissions and calls the official evaluator on all historical candidate/batch combinations. Neither audit path is imported by the inference engine or the application.

The reviewer queue exposes market observations and buyer assertions in separate collections alongside the original turn and adjudication fields. Reversal credit follows the latest explicit reviewer verification. Superseding a review preserves the prior append-only record and changes the aggregate count.

## Backend handoff

The compatibility route POST /api/copilot/query supports Hajar's existing single-question contract. Stateful evidence review stays on /api/session and /api/turn. Local CORS is opt-in for one exact Vite loopback origin. The judge-only synthetic catalog is isolated behind --demo and always runs in rehearsal mode. See [API reference](API_REFERENCE.md) and [Integration guide](INTEGRATION_GUIDE.md).

## E015 release default

The official predict.py entry point defaults to frozen E002-C. It shares the E001 expected-gain classifier and uses a separate policy-benefit regressor and 0.75 intervention threshold. Data and optional snapshot handling remain local. The CSV and dashboard details contracts are unchanged. API routes are preserved. See [Final model card](FINAL_MODEL_CARD.md) and [Python compatibility](PYTHON_COMPATIBILITY.md).
