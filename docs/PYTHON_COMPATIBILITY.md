# Python 3.9.6 release instructions

Use the exact 64-bit CPython 3.9.6 distribution. Check python -VV before creating the environment. On Windows, a normal 3.9.6 installation with venv is the simplest setup:

```powershell
& $python396 -VV
& $python396 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-py39.txt
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

The verification ran on the official Windows AMD64 embeddable Python 3.9.6 distribution with wheel dependencies installed to a local site directory and that directory and the checkout added to python39._pth. The normal venv setup above uses the same pinned dependencies. Main direct pins are in requirements.txt and the tested transitive pins are in requirements-py39.txt. The standard-library-only synthetic demo starts with the exact interpreter using:

```powershell
.venv/Scripts/python.exe -B -m novarithm.web --demo --port 8765
```

For real prediction use an authorized, local official data package and build a local data-dir. Run predict.py with --data-dir PATH and --out FILE. Add --dashboard-details PATH to emit a matching probability and provenance artifact. Read the full validation and integration commands in [Integration guide](INTEGRATION_GUIDE.md). A fresh model is trained on the supplied historical input. In-memory LightGBM model serialization and reload were also verified. Keep datasets, predictions, environments and logs outside Git.
