# API reference

Base URL: `http://localhost:8000` locally, or your Render URL. Interactive docs at `/docs`; machine-readable
spec in [openapi.yaml](openapi.yaml) ([swagger.html](swagger.html) to browse it). All bodies are JSON. Weights, returns and fees are **decimals**
(`0.35` = 35%). Amounts are CAD.

If `ROBO_API_KEY` is set, send it as the header `X-API-Key`.

## Errors

Every error has the same shape, with a message the chat can show the client:

```json
{"detail": {"error": "invalid_basket", "message": "AGQ cannot be used in a portfolio (leveraged or inverse funds are catalogue-only)."}}
```

| Status | `error` | When |
|---|---|---|
| 401 | `unauthorized` | API key required and missing or wrong |
| 404 | `unknown_ticker`, `unknown_topic` | Lookup by id failed |
| 422 | `invalid_basket` | Unknown or ineligible funds, fewer than 2 distinct funds |
| 422 | `not_enough_data` | Funds share fewer than 36 months of history |
| 422 | `invalid_risk_level`, `invalid_weights`, `invalid_request` | Bad input |

Tickers are flexible: `XIC.TO`, `XIC`, `xic` and `XIC CN` all work.

**Scenarios.** `/advise`, `/optimize`, `/simulate`, `/backtest` and `/frontier` accept `"scenario"`:
`"long_run"` (scenario a, 5% market premium, the default) or `"historical"` (scenario b, the premium
measured in the data, about 9.3%). `POST /scenarios` compares the two.

---

## Chat

### `POST /advise`
One call for the whole flow. Send whatever is known so far.

**Request**
```json
{
  "answers": {"horizon": "7to15", "withdrawals": "none", "emergency_fund": "gte3m", "income": "steady",
              "drop_reaction": "hold", "range_choice": "b", "goal": "balanced", "experience": "some"},
  "persona": null,
  "filters": {"cad_only": true},
  "tickers": null,
  "amount": 10000
}
```
All fields are optional. `risk_level` skips the questionnaire; `tickers` uses the client's own funds
instead of a suggestion; `client_adjustment: "more_cautious"` moves one level towards caution; `years`
sets the outcome horizon (default from the horizon answer); `scenario` picks the market premium.

**Response while answers are missing**
```json
{
  "status": "needs_more_info",
  "missing_fields": ["withdrawals", "emergency_fund", "income", "..."],
  "next_question": {
    "id": "withdrawals", "group": "capacity",
    "text": "Will you need to take money out regularly, for example to cover living costs?",
    "why": "Regular withdrawals mean selling, sometimes at a bad moment.",
    "options": [{"value": "most", "label": "Yes, most of it"}, {"value": "some", "label": "Yes, some of it"},
                {"value": "none", "label": "No"}]
  },
  "answers_so_far": {"horizon": "gt15"},
  "errors": []
}
```

**Response when complete**: `status: "ok"` plus `risk_profile` (as `/risk-profile`), `selection` (as
`/suggest`, or the client's tickers) and `portfolio` (as `/optimize`).

---

## Profiles and questionnaire

| Method | Path | Returns |
|---|---|---|
| GET | `/risk-levels` | The three levels with lambda and guard-rails |
| GET | `/personas` | Preset personas with pre-filled answers and filters |
| GET | `/risk-questions` | Questions, `why` text and allowed answer values |
| POST | `/risk-profile` | Scores answers (partial is fine) |

### `POST /risk-profile`
```json
{"answers": {"horizon": "7to15", "withdrawals": "none", "emergency_fund": "gte3m", "income": "steady",
             "drop_reaction": "hold", "range_choice": "b", "goal": "balanced", "experience": "some"}}
```
```json
{
  "complete": true, "level": "mid", "label": "Balanced",
  "capacity_score": 8, "willingness_score": 6, "capacity_level": "low", "willingness_level": "mid",
  "overrides": [], "contradictions": [],
  "confirmation_text": "Your answers suggest a balanced approach. For $10,000, a typical year might end between about $10,005 and $11,193. In a bad year (1 in 20) it could fall to around $9,200. Does that feel right? You can choose to be more cautious if you prefer.",
  "missing_fields": [], "next_question": null, "errors": []
}
```
`capacity_level` and `willingness_level` use the same keys as the levels (`low` = adventurous).

---

## Selection tool

### `GET /etfs`
Query parameters (all optional): `asset_classes`, `regions`, `exclude_regions` (repeatable), `cad_only`,
`hedged`, `esg_only`, `exclude_sector_theme`, `exclude_sectors`, `max_fee`, `passive_only`,
`exclude_crypto`, `search`, `include_ineligible`.

`GET /etfs?asset_classes=Equity&regions=Canada&cad_only=true` returns `{"count": n, "etfs": [...]}`.

### `GET /etfs/{ticker}`
```json
{
  "ticker": "XIC.TO", "name": "iShares Core S&P/TSX Capped Composite Index ETF", "issuer": "iShares (BlackRock)",
  "asset_class": "Equity", "region": "Canada", "management_style": "Passive", "trading_ccy": "CAD",
  "expense_ratio": 0.0006, "expense_ratio_basis": "Issuer MER (supplement, checked 2026-11-09)",
  "vol_ann": 0.1234, "n_months": 60, "equity_exposure": 0.998, "lookalike_group": "VCN.TO",
  "optimizer_eligible": "Yes", "data_warnings": []
}
```
(abridged; about 25 fields)

### `GET /building-blocks`
The slots used for suggestions.

### `POST /suggest`
```json
{"risk_level": "balanced", "persona": null, "filters": {"passive_only": true}}
```
```json
{
  "tickers": ["VCN.TO", "QUU.TO", "XEF.TO", "VEE.TO", "VAB.TO", "VBU.NE", "CASH.TO"],
  "picks": [{"slot": "ca_equity", "slot_label": "Canadian equity", "ticker": "VCN.TO",
             "name": "Vanguard FTSE Canada All Cap Index ETF", "expense_ratio": 0.0005,
             "reason": "Best of 3 candidates: index fund, 60 months of history, fee 0.05%."}, "..."],
  "skipped_slots": [], "candidates_considered": 99
}
```

---

## Portfolio

### `POST /optimize`
```json
{"tickers": ["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"], "risk_level": "balanced",
 "min_weights": null, "years": 1, "amount": 10000, "drop_duplicates": true, "scenario": "long_run"}
```
```json
{
  "risk_level": {"key": "mid", "label": "Balanced", "risk_aversion": 6.1},
  "weights": {"XAW.TO": 0.35, "ZAG.TO": 0.35, "XIC.TO": 0.2, "CASH.TO": 0.1},
  "holdings": [{"ticker": "XAW.TO", "name": "iShares Core MSCI All Country World ex Canada Index ETF",
                "asset_class": "Equity", "weight": 0.35, "amount": 3500.0, "expected_return": 0.0753,
                "volatility": 0.1178, "beta": 1.0, "risk_contribution": 0.4976, "expense_ratio": 0.0022}, "..."],
  "asset_class_mix": {"Equity": 0.55, "Fixed Income": 0.35, "Cash": 0.1},
  "metrics": {"expected_return": 0.0567, "volatility": 0.0779, "sharpe_ratio": 0.402, "equity_share": 0.5476,
              "bonds_and_cash_share": 0.45, "weighted_fee": 0.0013, "bad_year_return": -0.0715},
  "explanation": ["For a balanced profile, the portfolio holds about 55% in stocks and 45% in bonds and cash.", "..."],
  "warnings": ["Limit reached: XAW.TO is at the 35% per-fund cap.", "..."],
  "removed_duplicates": [], "suggestions": [],
  "data": {"months_used": 59, "window_start": "2021-12-31", "window_end": "2026-10-31",
           "risk_free_rate": 0.0253, "risk_free_source": "3-month Government of Canada T-bill yield (Bank of Canada V122531)",
           "scenario": "long_run", "scenario_label": "Scenario (a): long-run market premium", "market_premium": 0.05,
           "data_as_of": "2026-10-31"},
  "outcomes": {"headline": {"text": "For $10,000, a typical year might end between $9,254 and $12,028 (90% of simulated years). The chance of losing money over one year is about 25%.", "...": "..."}, "...": "..."}
}
```

`months_used` is 59 here because CASH.TO starts in December 2021; full-history baskets use 60.

### `POST /scenarios`
`{"risk_level": "balanced"}` (optionally `tickers`, `persona`, `filters`, `amount`). The same basket under
both premium scenarios:
```json
{
  "risk_level": "Balanced",
  "scenarios": {
    "long_run":   {"label": "Scenario (a): long-run market premium", "market_premium": 0.05,
                   "weights": {"...": "..."}, "metrics": {"expected_return": 0.0591, "volatility": 0.0806, "equity_share": 0.6021, "...": "..."}},
    "historical": {"label": "Scenario (b): market premium measured over the data window", "market_premium": 0.0926,
                   "weights": {"...": "..."}, "metrics": {"expected_return": 0.0962, "volatility": 0.0913, "equity_share": 0.7, "...": "..."}}
  },
  "difference": {"expected_return": 0.0371, "equity_share": 0.0979},
  "note": "Scenario (b) uses the premium the market actually earned over T-bills in 2021 to 2026, ..."
}
```

### `POST /simulate`
`{"weights": {"XIC.TO": 0.25, "XAW.TO": 0.35, "ZAG.TO": 0.40}, "years": 10, "amount": 10000}`

Returns `headline` (range, bad-year value, chance of loss, a sentence), and for each model (`normal`,
`historical`) the one-year percentiles and a `fan_chart`: one row per year with `p5`, `p25`, `p50`, `p75`,
`p95` values in dollars, ready to plot.

### `POST /backtest`
`{"risk_level": "balanced"}` (optionally `tickers`, `persona`, `filters`). Returns `test_period`,
per-strategy `results` (annual return, volatility, Sharpe, max drawdown, total return, `growth_of_10000`
series) for the optimizer, 60/40, VBAL and equal weights, the `rebalances` log and a `caveat`.

### `POST /frontier`
`{"tickers": ["XIC", "XAW", "ZAG", "CASH"], "risk_level": "balanced"}`. Returns frontier `points`
(volatility, expected return), where each `risk_levels` portfolio sits, and each fund's own point.

---

## Learn

| Method | Path | Returns |
|---|---|---|
| GET | `/learn` | `[{id, title, summary}]` in display order |
| GET | `/learn/{id}` | `{id, title, summary, source, body (Markdown), live_examples}` |

Topic ids: `what-is-an-etf`, `key-terms`, `how-etfs-work`, `types-of-etfs`, `canadian-market`,
`robo-adviser`, `fees`, `risk-and-volatility`, `currency-hedging`, `leveraged-etfs`.

---

## Meta

`GET /health` (status, fund counts, data date) and `GET /assumptions` (CAPM settings in use: market proxy,
T-bill risk-free rate and basis, both scenario premiums).
