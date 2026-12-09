# E015 release verification

## Release scope

The E015 release is isolated from the research, integration, frontend and reviewer deployment branches. The Prediction Engine defaults to frozen E002-C. E001 remains selectable. The [Final model card](FINAL_MODEL_CARD.md) gives the configuration, separate historical batch results, uncertainty and the reason the E014 hybrid remains experimental. E010–E014 evaluation scripts and aggregate reports are included.

## Exact Python and official prediction results

Verified on the official Windows AMD64 CPython **3.9.6** embeddable distribution (v3.9.6:db3ff76) and the pins in requirements-py39.txt. All 40 Python source files compiled and **19 automated tests passed**. NumPy, pandas, SciPy, scikit-learn, LightGBM and XGBoost imported. The LightGBM model-string reload preserved probabilities. Missing optional tables and fields were exercised.

The default entry point generated 3,000 B06 predictions in 4.67 and 4.65 seconds on this machine. The official validator accepted all rows. Both outputs were byte-identical and matched the earlier frozen E011 E002-C CSV. Output SHA-256 was 3625a38196e04ca8d90bce01e23c3a878ca38b788bbd8e9fb6b9645bbe6cd492. The sidecar joined to all 3,000 records and supplied predicted tier, probabilities, model identifier and cutoff. B06 outcomes were unavailable and unused.

The exact interpreter also started the synthetic and official-data API processes on loopback. Those tests used real HTTP requests. The normal fresh-venv procedure uses the same pins, while the automated verification used an isolated embeddable executable and wheel directory. See [Python compatibility](PYTHON_COMPATIBILITY.md).

## Hajar frontend compatibility

Read-only inspection of GitHub feature/hajar-frontend at ee3c7efafa660035aefa56e43a3ddb51fb96c76e found the following:

| Capability | Backend verification | Hajar branch status |
|---|---|---|
| Product search and selection | GET /api/products and session select passed | App still selects hardcoded NV-prefixed placeholders. GET /api/products integration is open. |
| Prediction details | Real artifact loaded tier, score, probabilities and provenance | The current client does not consume the prediction record. |
| Single-question Copilot | Existing POST /api/copilot/query and CORS preflight passed with a real item ID | Request and response shapes match. The actual NV-2048 placeholder was rejected with 400 as expected. |
| Provenance | Real endpoint returned manifest-linked evidence; fixtures passed source/freshness checks | Client consumes title, URL, excerpt and verification summary. Rich metadata and graph require additional wiring. |
| Contradiction, abstention and reconsideration | Stateful HTTP walkthrough verified missing-evidence abstention, directional change and conflicting-evidence abstention | Single-question adapter starts a new session per request. Stateful UI needs /api/session and /api/turn. |
| Override history | Stateful HTTP verified a distinct override with unchanged assessment | Existing client does not expose the stateful override contract. |

Backend contract verified. End-to-end integration of Hajar's frontend remains open. Keep the item IDs returned by the backend and use one exact Vite origin configured through --frontend-origin. Hajar's branch and the separate reviewer deployment were not edited. No independent human evaluation was credited.

## Public-repository audit

Fetched and examined the four advertised GitHub heads before adding the release, including the frontend and reviewer deployment. Checked every local ref, all 14 reachable pre-release commits and 107 unique blobs, and searched all historical filenames. The remote advertised no tags. Checked patterns for credential literals and token formats, private keys, user-specific absolute paths, dataset and prediction record headers, sensitive artifact paths and Git LFS pointers. The sole binary was the visually inspected decorative frontend PNG. No confidential artifacts, secrets or LFS pointers were found in that scope. The authenticated GitHub API confirmed private visibility, zero releases and zero release assets. The E015 staged changes were separately scanned before committing.

This was a repository-content audit of reachable, advertised history and disclosed release assets. It does not inspect external hosting secrets, forks or inaccessible objects. The repository remains private. The sanitized release is prepared without a visibility change.
