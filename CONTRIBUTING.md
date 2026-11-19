# Contributing

Thanks for helping. A few rules keep the repo easy to work in and the results trustworthy.

## Workflow

1. Create a branch from `main`: `git checkout -b your-name/short-description`.
2. Make your change, with tests if you change behaviour.
3. Run the checks:
   ```bash
   pytest
   ruff check . && ruff format .
   ```
   If you changed an endpoint, a request model or the model's numbers, refresh the Swagger spec first
   (`tests/test_openapi.py` fails until you do):
   ```bash
   python -m scripts.capture_examples && python -m scripts.export_openapi
   ```
4. Open a pull request and ask Yemi (or another teammate) to review.

## Where to change what

| I want to change... | Edit |
|---|---|
| An assumption (market premium, risk-free series or basis, market proxy, default scenario) | `app/config.py`, then run `python -m scripts.calibrate` |
| A risk level's guard-rails or lambda | `app/core/profiles.py`, then re-run the calibration and tests |
| A questionnaire question or its wording | `app/core/risk.py` (keep the `value` codes stable; the chat uses them) |
| A persona | `app/core/profiles.py` |
| A building block (how funds are picked) | `SLOTS` in `app/core/selection.py` |
| An endpoint's description or examples | `app/api/docs.py`, then `python -m scripts.capture_examples` and `python -m scripts.export_openapi` |
| ETF education text | the Markdown files in `content/learn/` (no code needed) |
| The data | replace the files in `data/` with a new export from the team, then run `pytest` |

## Conventions

- Python 3.11+, formatted with `ruff format`, line length 120.
- Keep the logic in `app/core` (no HTTP code there) and keep `app/api` thin.
- Every modelling choice gets a comment saying *why*, and a line in `docs/decisions.md` if it is a judgement call.
- Never commit secrets. Settings go in environment variables (see `.env.example`).
- Never fill missing returns with zero, and never subtract fees from returns (they are already net of fees).
