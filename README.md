# NOVARITHM backend

Team ZENITH Â· SHEIN AI Innovation Challenge O1

This branch defaults to the frozen E002-C Prediction Engine and contains, Copilot and local HTTP API. The existing diagnostic dashboard is included as a judge harness. Hajar's separate frontend is developed on feature/hajar-frontend.

## Setup

Use Python **3.9.6** for the tested release configuration. In PowerShell from this checkout:

```powershell
py -3.9 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-py39.txt
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

Direct package versions are pinned in requirements.txt: NumPy 1.26.4, pandas 2.2.3, SciPy 1.13.1, scikit-learn 1.5.2, LightGBM 4.5.0 and XGBoost 2.1.4. The observed transitive environment is recorded under docs/INTEGRATION_GUIDE.md. The synthetic web demo itself uses Python's standard library.

## Judge demonstration without restricted data

```powershell
py -3.9 -B -m novarithm.web --demo --port 8765
```

Open http://127.0.0.1:8765/. DEMO items and their scores, tiers and assertions are synthetic. The rules, evidence verification, audit trail and HTTP endpoints are real. See the walkthrough in [Integration guide](docs/INTEGRATION_GUIDE.md).

For a real run, obtain the official package through authorized channels and keep it local. Follow [the setup and launch steps](docs/INTEGRATION_GUIDE.md#real-local-data). The branch contains no organizer dataset, private prediction bank, weights or human-review records.

- [API reference](docs/API_REFERENCE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [E011 validation](docs/E011_results.md)
- [E012 independent audit](docs/E012_results.md)

- [Final model card](docs/FINAL_MODEL_CARD.md)
- [Exact Python compatibility](docs/PYTHON_COMPATIBILITY.md)
