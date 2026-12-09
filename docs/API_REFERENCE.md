# API reference

Default server is http://127.0.0.1:8765. POST requests use JSON objects with string or null values and a maximum body of 8 KiB. API input errors use HTTP 400 with error/detail. Origin or host rejection uses 403. Unknown routes use 404. Loopback reviewer application, single process and no production authentication.

| Method and path | Input | Output |
|---|---|---|
| GET /api/products | Optional q, category, one-based page | products, total, catalog_size, scored, categories, mode, counts. Products contain item, category, attributes, rank and nullable prediction. |
| POST /api/session | {} | session token |
| POST /api/turn | session, item, action plus fields below | trace, rank, active, messages, overrides, change, sequence, checks, reasons, audit_context, counts |
| POST /api/copilot/query | product_id, question | answer, evidence, uncertainty, missing_information, trace_id, prediction, trace, synthetic |
| OPTIONS | A configured local frontend origin | CORS preflight on the opted-in origin |

Turn actions: select, explain, attributes, shop, graph, conflicts, reassess, ranking, market. Chat takes text. Challenge takes code. Submit takes code, result (pass/fail), reference and excerpt. Cap takes a numeric string limit or an empty string to clear. Override takes code, decision (allow/reject) and text. Start each item with select. The query adapter performs a fresh select and chat per request. Use the session API for persistent multi-turn challenges and overrides. Trace IDs are local journal sequence identifiers, scoped to the running journal.

Trace schema version 2 carries product, eligibility, conclusion, without_external, commercial_prediction, claims, nodes, edges, uncertainty, decision_reasons and assessed_at. Eligibility and conclusion use allow/reject/abstain. Claim status includes supported, contradicted, unverified, conflict and context. Evidence graph relations describe support, contradiction and context. Buyer overrides appear in their own list. Changes include the original decision, challenge, evidence introduced, revised decision, overturned flag and reason.

Compatibility evidence uses source_id, title, optional URL/publication date/excerpt, verification_status (verified/unverified/conflicting), and extra source_record, kind, relation, verification, observed_at and retrieved_at fields. Buyer assertions never become independently verified external sources. Missing evidence is expressed as a nullable field or an unavailable record. Synthetic mode is explicit in catalog mode and the query response. An unknown uncertainty level indicates the backend has no numerical reliability estimate.

Prediction records carry item_id, ranking_score, engine_decision for real submissions, trained_through, artifact_sha256, source and cutoff_provenance. A matching details schema v1 adds predicted_tier, tier_probabilities and optional model_id/model_config. rank uses descending score and lexical item ID for ties. The probability artifact is verified against the exact submission bytes. Submission CSV remains UTF-8 item_id,score,decision. The frozen candidates are e001, e002c-policy and category-merchant-reg.
