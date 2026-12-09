# Integration guide

## Synthetic judge walkthrough

Launch the README demo and search DEMO-001. Compare rank and predicted tier with listing eligibility. DEMO-002 starts reject and DEMO-003 starts abstain for missing listing evidence. On DEMO-001 open R09 and submit a failed audit with reference DEMO-QA-1 and a clearly synthetic finding. The review goes allow → abstain → reject. Inspect the graph, then add an opposing pass assertion referencing DEMO-QA-2. Observe conflict and abstention. Record an explicit buyer override and inspect its history. Use the graph to see that assertions and decisions stay separate. Demo mode never queries external sources or increments genuine human counters.

## Real local data

```powershell
$package = 'PATH_TO_AUTHORIZED_OFFICIAL_PACKAGE'
New-Item -ItemType Directory -Force logs/backend-demo | Out-Null
.venv/Scripts/python.exe -B (Join-Path $package make_local_datadir.py) --src $package --out logs/backend-demo/data --mode public
.venv/Scripts/python.exe -B predict.py --data-dir logs/backend-demo/data --out logs/backend-demo/prediction.csv --dashboard-details logs/backend-demo/details.json
.venv/Scripts/python.exe -B (Join-Path $package validate_submission.py) --pred logs/backend-demo/prediction.csv --items logs/backend-demo/data/test.csv
.venv/Scripts/python.exe -B -m novarithm.web --package $package --predictions logs/backend-demo/prediction.csv --details logs/backend-demo/details.json --trained-through B05 --frontend-origin http://localhost:5173
```

For Hajar's existing dev frontend, set VITE_API_BASE_URL=http://127.0.0.1:8765 in the local Vite environment and use http://localhost:5173. If using http://127.0.0.1:5173, configure that exact backend origin instead. Restart Vite after configuring the variable. Send actual item IDs from GET /api/products. The adapter does not map arbitrary frontend placeholder IDs to real listings. If Hajar's UI needs multi-turn review, wire the explicit session API in the API reference. No changes to her branch are required for the single-question transport.

E001 is the existing official prediction entry point and dashboard tier source. The E011 candidate runner emits frozen E002-C and regularized category/merchant submissions. Use its optional --dashboard-details PATH to export the matching probabilities and model configuration for either candidate. Each sidecar must match its own CSV. The decision and evidence layers never alter predictions or feed buyer outcomes into training.

Validated transitive versions were cloudpickle 3.1.3, joblib 1.6.0, python-dateutil 4.0.0, pytz 2026.6, threadpoolctl 3.8.0 and tzdata 2026.6. Playwright 1.51.0 is optional for the browser runner. Validate official output locally and use evaluation/replay.py for two-run public reproducibility. Historical outcomes were B03–B05 only. B06 is unlabeled here. External evidence requires public FRED access and may be unavailable. No human evaluation is represented by synthetic or rehearsal turns.
