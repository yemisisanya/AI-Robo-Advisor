# Scripts

Run from the repository root.

| Command | What it does | When |
|---|---|---|
| `python -m scripts.calibrate` | Finds the risk aversion (lambda) that gives each level its target stock share, and prints the one-year outcome ranges quoted by the questionnaire | After changing the data, CAPM settings or risk levels. Paste the printed values into `app/core/profiles.py` and `app/core/risk.py`, then run `pytest` |
| `python -m scripts.export_openapi` | Writes `docs/openapi.json` | After changing any endpoint, so the Lovable team has the latest contract |
