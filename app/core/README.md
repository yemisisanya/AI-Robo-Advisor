# `app/core`: the engine

Everything the API does lives here: loading the data, the risk questionnaire, fund selection,
estimation, the optimizer, simulation and the backtest. There is no HTTP code in this folder.
`app/api/routes.py` only parses requests and calls these functions, so every step can be run and
tested from plain Python.

The finance behind each step is in [docs/methodology.md](../../docs/methodology.md). This page covers
the code: what each module does, its main functions, how they connect and where to change things.

## How a request flows

`POST /advise` runs the whole chain. The other endpoints call parts of it.

```mermaid
flowchart LR
    A[answers] --> R[risk.assess]
    R -->|incomplete| Q[next question]
    R -->|risk level| S[selection.suggest]
    S -->|4 to 10 tickers| P[portfolio.build_portfolio]
    P --> C[selection.check_basket]
    C --> E[estimation.estimate]
    E -->|mu, Sigma| O[optimizer.optimize]
    O --> X[explain.explain]
    O --> M[simulate.simulate]
    X --> OUT[response]
    M --> OUT
    D[(data.get_market_data)] -.-> S
    D -.-> C
    D -.-> E
    L[profiles.RISK_LEVELS] -.-> S
    L -.-> O
```

1. **`risk.assess`** scores the answers. If any are missing, it returns the next question and stops.
2. **`selection.suggest`** picks one fund per building block for that risk level (skipped when the
   client chose their own funds).
3. **`portfolio.build_portfolio`** runs the rest:
   - `check_basket` validates the tickers and drops look-alike funds.
   - `estimate` builds the expected returns (CAPM) and the covariance (Ledoit-Wolf).
   - `optimize` solves for the weights within the level's limits.
   - `explain` writes the plain-English lines.
   - `simulate` gives the range of outcomes.

## Modules

| File | Does | Main entry points | Called by |
|---|---|---|---|
| [`data.py`](data.py) | Loads the four data files once; derives eligibility, equity exposure, look-alike groups, stale-price flags, the T-bill series | `get_market_data()`, `MarketData` | everything |
| [`profiles.py`](profiles.py) | The three risk levels (lambda and limits) and the six personas | `RISK_LEVELS`, `resolve_level()`, `PERSONAS` | risk, selection, optimizer, routes |
| [`risk.py`](risk.py) | The 8-question questionnaire: capacity vs willingness, overrides, contradictions, next question | `assess()`, `QUESTIONS` | advise, `/risk-profile` |
| [`selection.py`](selection.py) | Client filters, building blocks, suggestions, basket checks | `suggest()`, `check_basket()`, `apply_filters()`, `FundFilters` | advise, portfolio, `/etfs`, `/suggest` |
| [`estimation.py`](estimation.py) | Common window, Ledoit-Wolf covariance, validity check, CAPM expected returns, premium scenarios | `estimate()`, `Estimates` | portfolio, backtest, `/simulate`, `/frontier` |
| [`optimizer.py`](optimizer.py) | Constrained mean-variance; relaxes limits only when a basket can't meet them | `optimize()`, `efficient_frontier()` | portfolio, backtest, `/frontier` |
| [`explain.py`](explain.py) | Plain-English summary of a result | `explain()` | portfolio |
| [`simulate.py`](simulate.py) | Monte Carlo outcome ranges (normal and historical bootstrap) | `simulate()` | portfolio, `/simulate` |
| [`portfolio.py`](portfolio.py) | The shared pipeline and the scenario comparison | `build_portfolio()`, `compare_scenarios()` | advise, `/optimize`, `/scenarios` |
| [`advise.py`](advise.py) | The one-call flow for the chat | `advise()` | `/advise` |
| [`backtest.py`](backtest.py) | Walk-forward backtest against 60/40, VBAL and equal weights | `backtest()` | `/backtest` |
| [`learn.py`](learn.py) | ETF education topics from `content/learn/`, with live examples | `load_topics()`, `topic_with_examples()` | `/learn` |

## Module reference

### `data.py`

Reads `data/` once per process and keeps everything in memory, so requests never touch the disk.

- **`get_market_data() -> MarketData`**: the cached singleton. Loaded at start-up (about 70 ms).
- **`MarketData`** holds:
  - `funds`: one row per fund (catalogue columns plus derived ones)
  - `returns`: monthly returns, one column per fund
  - `tbill_yields`: annual T-bill yields by month
  - `rf_monthly`: the risk-free return for each month, which is the previous month's yield / 12
  - `data_as_of`, `symbols`
- **Methods:** `resolve(ticker)` turns `XIC`, `xic` or `XIC CN` into `XIC.TO` (or `None`);
  `risk_free_rate(as_of, window)` gives the rate used in CAPM; `fund_record(ticker)` gives the JSON for
  `/etfs`; `eligible` lists the funds the optimizer may use.
- **Derived columns:** `eligible`, `group`, `equity_exposure` (with look-through for balanced funds),
  `defensive_exposure`, `is_sector_theme`, `is_leveraged`, `n_months`, `stale_months`, `lookalike_group`,
  `data_warnings`.
- **Rules it enforces** (from the team): blank months stay blank, never zero; leveraged and inverse
  funds are catalogue-only; fees are never subtracted again (returns are already net of fees).
- At start-up it compares its own figures with `q4_covariance_diagnostics.csv` and logs any drift.

### `profiles.py`

- **`RiskLevel`**: `key` (`high`, `mid`, `low` = risk *aversion*), `label`, `risk_aversion` (lambda),
  `target_equity`, `equity_min`/`equity_max`, `min_defensive`, `max_weight`, caps on sector/theme,
  commodity, real estate and cash, and `slots` (the building blocks suggested at that level).

  | Key | Label | lambda | Stocks | Min bonds + cash | Max per fund | Max cash |
  |---|---|---|---|---|---|---|
  | `high` | Cautious | 11.2 | 20 to 40% | 55% | 40% | 25% |
  | `mid` | Balanced | 6.1 | 50 to 70% | 25% | 35% | 10% |
  | `low` | Adventurous | 4.1 | 80 to 97% | 3% | 35% | 5% |

  lambda is calibrated by `scripts/calibrate.py` so a diversified basket lands near 30, 60 and 90% stocks.
- **`resolve_level(value)`** accepts `cautious`/`balanced`/`adventurous` or `high`/`mid`/`low`.
- **`more_cautious(key)`**, **`most_cautious(*keys)`**: level arithmetic used by the questionnaire.
- **`Persona`**: `prefill` answers, `filters`, `extra_slots`, and `always_ask` (questions never
  pre-filled). Six personas in `PERSONAS`.

### `risk.py`

- **`assess(answers, persona=None, client_adjustment=None) -> Assessment`**
  1. Merges persona pre-fills with the client's answers (the client's win) and drops invalid ones into
     `errors`.
  2. If anything is missing, returns `complete=False` with `missing_fields` and `next_question`.
  3. Scores **capacity** (horizon, withdrawals, emergency fund, income; max 9 points) and **willingness**
     (reaction to a fall, preferred range, goal, experience; max 11). Each maps to a level: under 40% of
     the maximum is `high`, under 75% is `mid`, otherwise `low`. The more cautious of the two wins.
  4. **Overrides:** money needed within 3 years means Cautious. Withdrawing most of it, no emergency
     savings, or "sell everything" after a fall caps the level at Balanced.
  5. **Contradictions** are listed for the chat to raise, for example wanting growth but planning to sell
     after a fall.
  6. `client_adjustment="more_cautious"` moves one level safer. There is no way to move up.
- **`QUESTIONS`**: the wording, options and points. Keep the `value` codes stable; the app sends them.
- **`TYPICAL_RANGES`**: the dollar ranges in `confirmation_text`, from the calibration script.

### `selection.py`

The optimizer never sees the whole catalogue. The funnel is: 99 eligible funds, then client filters,
then one fund per building block, giving 4 to 10 funds.

- **`FundFilters`** (Pydantic): `asset_classes`, `regions`, `exclude_regions`, `cad_only`, `hedged`,
  `esg_only`, `esg_preferred`, `exclude_sector_theme`, `exclude_sectors`, `max_fee`, `passive_only`,
  `exclude_crypto`, `search`. Also the request model for `filters` in the API.
- **`apply_filters(funds, filters)`**: the rows that pass. **`merge_filters()`** adds a persona's filters.
- **`SLOTS`**: the 10 building blocks, each a rule on catalogue fields: Canadian, US, international and
  emerging equity, dividend income equity, Canadian bonds, global bonds (CAD-hedged), inflation-linked
  bonds, short-term bonds, cash.
- **`suggest(data, level, filters, persona) -> Suggestion`**: for each slot in the level (plus the
  persona's extra slots), ranks the candidates and takes the best one that isn't a look-alike of a fund
  already picked. Ranking: reliable prices, ESG (if preferred), Canadian listing, passive, full history,
  lower fee, larger fund. Each pick carries a plain-English `reason`.
- **`check_basket(data, tickers, level) -> BasketCheck`**: for client-chosen funds. Resolves tickers,
  rejects unknown and leveraged funds (`BasketError`), keeps the cheapest of each look-alike group,
  requires 2 or more funds, and adds tips (for example "add a bond fund").

### `estimation.py`

- **`estimate(data, tickers, as_of=None, scenario=None) -> Estimates`**
  1. **Common window:** months where every fund and the market proxy (XAW.TO) have a return. Needs at
     least 36 (`EstimationError` otherwise), and warns under 48.
  2. **Covariance:** `ledoit_wolf()` on the window, times 12, then `validate_covariance()` (symmetric,
     finite, positive semidefinite).
  3. **Expected returns (CAPM):** `rf + beta * premium`. Betas use monthly returns in excess of the
     T-bill rate. `rf` is the latest T-bill yield at the window end (or the window average if
     `ROBO_RISK_FREE_BASIS=average`).
  4. **Scenario:** `long_run` uses the 5% premium from config; `historical` uses the premium XAW earned
     over T-bills in the window (about 9.3%).
  - `as_of` cuts the data at a date, so the backtest never looks ahead.
- **`Estimates`**: `tickers`, `mu`, `cov`, `betas`, `window_returns`, `months_used`, window dates,
  `risk_free_rate`, `scenario`, `market_premium`, `warnings`, and `vols` (a property).

### `optimizer.py`

- **`optimize(data, est, level, min_weights=None) -> OptimizationResult`** solves

  ```
  maximise    w'mu - (lambda / 2) w' Sigma w
  subject to  sum(w) = 1,  min_weight_i <= w_i <= max_weight
              the level's limits (built by build_constraints)
  ```

  with SciPy's SLSQP, starting from a feasible point found by linear programming (`linprog`, HiGHS).
  - The per-fund cap becomes `max(level.max_weight, 1/n)`, because 2 funds can't each stay under 35%.
  - Caps on groups the basket doesn't hold are left out, since they're always met.
  - If the solver fails, it returns the feasible starting point rather than failing silently.
- **`build_constraints(data, tickers, level)`**: the limits as linear `Constraint`s, in order of
  importance: minimum bonds + cash, minimum stocks, maximum stocks, then caps on real estate,
  commodities, sector/theme and cash.
- **`_relax_until_feasible()`**: when a basket can't meet every limit (for example two stock funds for a
  cautious client), it drops limits from the least important end until a solution exists, then adds
  back any it can. Every dropped limit is reported in `relaxed` and becomes a warning.
- **`OptimizationResult`**: `weights`, `expected_return`, `volatility`, `sharpe_ratio`, `equity_share`,
  `defensive_share`, `weighted_fee`, `risk_contributions`, `relaxed`, `binding` (limits hit), `max_weight`.
- **`efficient_frontier(est, max_weight, points)`**: risk and return across a range of lambda, with
  only the bounds, for the frontier chart.

### `simulate.py`

- **`simulate(est, weights, years=1, amount=10000) -> dict`**: 10,000 paths (seed 42, so results repeat)
  under two models:
  - **normal**: monthly portfolio returns from a normal distribution with the model's mean and
    volatility. For fixed weights this matches simulating each fund with a Cholesky factor, and it's faster.
  - **historical**: real months of the portfolio's returns, resampled and re-centred on the model's
    mean, which keeps fat tails.
- The headline uses whichever model gives the worse 5th percentile. Output: `headline` (with the client
  sentence), and per model the one-year percentiles, chance of loss and a yearly `fan_chart`.

### `portfolio.py`, `advise.py`, `explain.py`

- **`build_portfolio(data, tickers, level, ...) -> dict`**: `check_basket`, `estimate`, `optimize`,
  `explain`, `simulate`. Returns the `portfolio` object of the API (holdings, metrics, explanation,
  warnings, data, outcomes).
- **`compare_scenarios(data, tickers, level)`**: the same basket under both premium scenarios.
- **`advise(data, answers, ...) -> dict`**: `assess`, then `suggest` (or the client's `tickers`), then
  `build_portfolio`. The outcome horizon comes from the horizon answer (2, 5, 10 or 20 years).
- **`explain(data, result, level)`**: the summary lines. The chat should read these rather than invent its
  own reasons.

### `backtest.py`

- **`backtest(data, tickers, level, train_months=36, rebalance_every=3, scenario=None) -> dict`**:
  estimates on data up to each quarter, holds the weights for the next quarter, repeats. Tests December
  2024 to October 2026 against 60/40 (XIC 25%, XAW 35%, ZAG 40%), VBAL and equal weights. Results are
  cached per basket, level and scenario.

### `learn.py`

- **`load_topics()`**: reads the Markdown files in `content/learn/` (header block plus body). Editing
  those files changes the content with no code change.
- **`topic_with_examples(data, topic_id)`**: a topic plus `live_examples` built from the current data
  by the functions in `LIVE_EXAMPLES`.

## Conventions

- **Units.** Returns, volatilities, weights and fees are decimals (`0.05` = 5%). The data is monthly;
  `mu` and `cov` are annual (times 12).
- **Tickers.** Always `XIC.TO` form inside the engine. Resolve user input with `data.resolve()` at the
  edge.
- **Errors.** Raise `BasketError`, `EstimationError` or `OptimizationError` (or `ValueError`) with a
  message a client can read. `app/main.py` turns them into `422` responses.
- **Settings.** Every assumption is in `app/config.py` (`ROBO_*` environment variables). Risk levels and
  personas are in `profiles.py`.
- **No look-ahead.** Anything time-based takes `as_of` and uses only data up to that date.
- **Deterministic.** Same inputs, same outputs: the simulation is seeded and there is no live data.

## Speed

Typical times on a laptop for a balanced client:

| Step | Time |
|---|---|
| `assess` | under 1 ms |
| `suggest` | about 45 ms |
| `estimate` | about 3 ms |
| `optimize` | about 8 ms |
| `simulate` (1 year / 10 years) | about 9 ms / 55 ms |

Data, topics and backtests are cached (`lru_cache`), so only the first call pays to load them.

## Changing things

| To change | Edit | Then |
|---|---|---|
| lambda or a level's limits | `RISK_LEVELS` in `profiles.py` | `python -m scripts.calibrate`, `pytest` |
| Market premium, risk-free basis, market proxy | `app/config.py` or `ROBO_*` variables | `python -m scripts.calibrate` |
| A question, its options or points | `QUESTIONS` in `risk.py` (keep `value` codes stable) | update `TYPICAL_RANGES` from the calibration |
| An override or contradiction | `assess()` in `risk.py` | add a test in `tests/test_risk.py` |
| A building block | `SLOTS` in `selection.py`, and add its key to a level's `slots` | `pytest tests/test_selection.py` |
| How funds are ranked in a block | `_rank()` in `selection.py` | |
| A new limit | `build_constraints()` in `optimizer.py`, in order of importance | `pytest tests/test_optimizer.py` |
| A persona | `PERSONAS` in `profiles.py` | |
| Education text | `content/learn/*.md` | |

After any change that affects API responses, refresh the Swagger spec:
`python -m scripts.capture_examples && python -m scripts.export_openapi`.

Tests for each module are in [`tests/`](../../tests/README.md).
