# Robo-Kit API

ETF selection, risk profiling and portfolio optimization for the **Robo-Kit** AI robo-adviser prototype
(group assignment, Q4: portfolio optimization, plus the API behind the Q5 chat prototype).

The API turns what a client tells the chat ("I'm 62, retiring in 3 years, and the 2022 drop scared me")
into a risk level, a small diversified basket of Canadian-listed ETFs, optimal weights, an
explanation and a range of possible outcomes. It also serves the Task 1 ETF education content.

> Educational prototype, not personal financial advice.

## Quick start

| Where | Swagger UI (try every endpoint in the browser) |
|---|---|
| Production | <https://robo-kit-api.onrender.com/docs> |
| Local | <http://localhost:8000/docs> (after the steps below) |

The production server is on Render's free plan: the first call after 15 idle minutes takes up to a minute.

## Run locally

​```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
​```

Then open <http://localhost:8000/docs>. To run the checks:
```bash
pytest                      # 81 tests, about 5 seconds
ruff check . && ruff format --check .
python -m scripts.calibrate        # re-calibrate risk levels after data or assumption changes
python -m scripts.capture_examples # refresh the example responses in the API spec
python -m scripts.export_openapi   # regenerate docs/openapi.yaml, openapi.json and swagger.html
```

## API reference (Swagger)

The OpenAPI 3.1 spec is committed in [`docs/openapi.yaml`](docs/openapi.yaml) (also
[`openapi.json`](docs/openapi.json)), generated from the code so it always matches the API. Every endpoint has
a description, request example, real response examples and its error codes.

- **Running server:** `<base URL>/docs` (Swagger UI, with "Try it out")
- **No server:** open [`docs/swagger.html`](docs/swagger.html) in a browser (download it from GitHub first),
  or paste `openapi.yaml` into <https://editor.swagger.io>
- **Postman or Insomnia:** import `docs/openapi.yaml`

## What it does

| Endpoint | Purpose |
|---|---|
| `POST /advise` | **The chat endpoint.** Answers so far, then either the next question or the full recommendation |
| `GET /risk-questions`, `POST /risk-profile` | Questionnaire wording, and scoring into cautious / balanced / adventurous |
| `GET /personas`, `GET /risk-levels` | Preset client types and the guard-rails for each risk level |
| `GET /etfs`, `GET /etfs/{ticker}` | **Selection tool**: filter and search the 100-fund catalogue |
| `POST /suggest` | A small diversified basket (one fund per building block) |
| `POST /optimize` | Optimal weights, metrics, explanation and outcome range for a basket |
| `POST /scenarios` | The same basket under premium scenario (a) long-run and (b) historical |
| `POST /simulate`, `POST /backtest`, `POST /frontier` | Outcome ranges, walk-forward backtest, efficient frontier |
| `GET /learn`, `GET /learn/{topic}` | Task 1 ETF education content, with live examples from the data |

Full contract with examples: [docs/api.md](docs/api.md).

## How it works

The client's answers set a **risk level** (the more cautious of their capacity and willingness to take
risk). Their preferences **filter** the 99 eligible ETFs, and one fund is chosen per **building block**
(Canadian equity, US equity, bonds, cash...), so the optimizer only ever sees 4 to 10 funds. Expected
returns come from **CAPM** (3-month T-bill rate + beta x the market premium); risk comes from a
**Ledoit-Wolf** covariance on the basket's shared months. A **mean-variance** optimizer then maximizes
`return - (lambda / 2) x variance` within the risk level's guard-rails, and a **Monte Carlo** simulation
shows the likely range of outcomes. Details: [docs/methodology.md](docs/methodology.md).

## Repository map

```
app/            API and engine (see app/README.md and app/core/README.md)
  api/          HTTP layer: request schemas and routes
  core/         data, estimation, risk, selection, optimizer, simulation, backtest, learn
content/learn/  Task 1 ETF education topics (Markdown, editable without code)
data/           Cleaned dataset from the team (see data/README.md)
docs/           Methodology, API, profiles, Lovable guide, chat tools, decisions
scripts/        Calibration and OpenAPI export
tests/          Unit, API and performance tests
```

## Model assumptions 

Set in [app/config.py](app/config.py) and [app/core/profiles.py](app/core/profiles.py); see
[docs/decisions.md](docs/decisions.md).

- Expected returns from **CAPM** (single factor), market proxy **XAW.TO**
- Market premium in two scenarios: **(a) long-run 5%** (default) and **(b) historical**, the premium
  actually earned over 2021 to 2026 (about 9.3%). Compare them with `POST /scenarios`.
- Risk-free rate: the **3-month Government of Canada T-bill yield** (Bank of Canada series V122531);
  the latest value (2.53%, October 2026) in CAPM, the monthly series for betas and the backtest
- Risk levels targeting about **30% / 60% / 90%** in stocks for cautious / balanced / adventurous
- No short selling, a cap per fund, and a minimum in bonds and cash for cautious clients

## Deploying

The repo includes a `Dockerfile` and a Render blueprint (`render.yaml`). On Render: **New > Blueprint**,
pick this repo, and set `ROBO_API_KEY` if you want the API protected. The free plan sleeps when idle, so
call `/health` a minute before a demo. Settings are listed in `.env.example`.

## Team

Yemi Awosanya, Teri Sproul, Karina Yan Ho, Sarita Panda, Anjolajesu Aderinto, Wei Lin.

This is a private repository; ask Yemi for access. See [CONTRIBUTING.md](CONTRIBUTING.md) before making
changes.
