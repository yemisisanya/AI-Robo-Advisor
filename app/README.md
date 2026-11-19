# `app/`: the API and the engine

Each module in `core/` is documented in [core/README.md](core/README.md).

```
app/
├── main.py            FastAPI app: start-up loading, CORS, optional API key, error handling, timing header
├── config.py          Every assumption in one place (overridable with ROBO_* environment variables)
├── api/
│   ├── schemas.py     Request models; their descriptions become the OpenAPI spec the chat AI reads
│   ├── docs.py        Endpoint descriptions, tags and error docs for the OpenAPI spec
│   ├── openapi_examples.json  Real responses used as spec examples (scripts/capture_examples.py)
│   └── routes.py      Thin HTTP handlers that call app/core
└── core/
    ├── data.py        Load the dataset once; eligibility, equity look-through, stale prices, look-alike groups
    ├── profiles.py    Risk levels (lambda + guard-rails) and personas
    ├── risk.py        Questionnaire: capacity vs willingness, overrides, partial answers, confirmation text
    ├── selection.py   Filters, building blocks, suggestions, basket checks
    ├── estimation.py  Common window, Ledoit-Wolf covariance, validation, CAPM expected returns
    ├── optimizer.py   Constrained mean-variance; relaxes guard-rails only when a basket can't meet them
    ├── explain.py     Plain-English lines for the chat
    ├── simulate.py    Monte Carlo outcome ranges (normal and historical bootstrap)
    ├── backtest.py    Walk-forward, out-of-sample backtest against benchmarks
    ├── portfolio.py   Pipeline used by /optimize and /advise
    ├── advise.py      One-call chat flow
    └── learn.py       Task 1 content loader plus live examples from the data
```

## Request flow for `POST /advise`

```
answers ──► risk.assess ──► incomplete? ──► return next question
                               │
                               ▼ complete
                         risk level (profiles)
                               │
             client tickers? ──┴── no ──► selection.suggest (filters + building blocks)
                               │
                               ▼
         portfolio.build_portfolio: check_basket ► estimate ► optimize ► explain ► simulate
```

## Design rules

- **Load once.** `get_market_data()` is a cached singleton loaded at start-up, so requests only do
  small-matrix work on 4 to 10 funds (typically 50 to 150 ms for a full `/advise`).
- **Core has no HTTP.** Everything in `core/` can be called from a notebook or a test.
- **Errors are messages.** Domain errors (`BasketError`, `EstimationError`, `OptimizationError`) become
  422 responses with a sentence the chat can show the client.
