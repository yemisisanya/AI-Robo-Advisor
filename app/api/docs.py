"""Text and examples for the OpenAPI spec (Swagger UI at /docs, docs/openapi.yaml in the repo).

Routes pull their description, request examples and response examples from here with ``**docs("name")``,
so app/api/routes.py stays short. The response examples are real responses captured by
scripts/capture_examples.py into openapi_examples.json; re-run that script after changing the model.
"""

from __future__ import annotations

import json
from pathlib import Path

_EXAMPLES_FILE = Path(__file__).resolve().parent / "openapi_examples.json"
EXAMPLES: dict = json.loads(_EXAMPLES_FILE.read_text()) if _EXAMPLES_FILE.exists() else {}

API_DESCRIPTION = """
Turns a client's questionnaire answers into a portfolio of Canadian ETFs, with weights, expected
outcomes and plain-English explanations. Built for the Robo-Kit prototype (Lovable app and chatbot).

**Educational prototype, not personal financial advice.**

## Quickstart

1. `GET /risk-questions` and show the 8 questions, laid out however the app likes.
2. `POST /advise` with the answers so far. If `status` is `needs_more_info`, show `next_question` and repeat.
3. When `status` is `ok`, show `portfolio`.

Everything else is optional: extra screens, single steps of `/advise`, or material for the report.

## Conventions

| | |
|---|---|
| Format | JSON in and out (`application/json`) |
| Units | Money in CAD; rates and weights as decimals (`0.35` = 35%) |
| Tickers | Accepted as `XIC.TO`, `XIC`, `xic` or `XIC CN`; returned as `XIC.TO` |
| Data | Monthly returns to October 2026; no live prices |
| Speed | 40 to 150 ms. A sleeping free-tier server takes about a minute to wake: call `GET /health` when the app opens |

## Authentication

None by default. If the server sets `ROBO_API_KEY`, send it in the `X-API-Key` header on every call.

## Errors

Every error returns `{"detail": {"error": "<code>", "message": "<plain English>"}}`. The message is
safe to show a client.

| Status | `error` | When |
|---|---|---|
| 401 | `unauthorized` | Missing or wrong `X-API-Key` |
| 404 | `unknown_ticker`, `unknown_topic` | The fund or topic in the path does not exist |
| 422 | `invalid_basket` | Unknown ticker, fewer than 2 different funds, or a leveraged fund such as AGQ |
| 422 | `invalid_risk_level` | `risk_level` is not cautious, balanced or adventurous |
| 422 | `not_enough_data` | The funds share fewer than 36 months of history |
| 422 | `invalid_weights` | Weights do not add up to 1 |
| 422 | `optimization_failed` | The risk level's limits can't be met with these funds |
| 422 | `invalid_request` | Any other invalid value |
| 422 | (list) | Malformed request body: `detail` is a list of `{loc, msg, type}` |

Invalid questionnaire answers are not errors: `/advise` and `/risk-profile` return 200, list them in
`errors`, and ask the question again.
"""

TAGS = [
    {"name": "chat", "description": "The one call the app and chatbot need: answers to a finished portfolio."},
    {"name": "profiles", "description": "Risk questionnaire, personas and the three risk levels."},
    {"name": "selection", "description": "The fund catalogue and basket suggestions."},
    {"name": "portfolio", "description": "The optimizer and the tools around it: outcomes, backtest, frontier."},
    {"name": "learn", "description": "ETF education content from Task 1, for the chatbot and info pages."},
    {"name": "meta", "description": "Service status and the model assumptions in use."},
]

ERROR_SCHEMA = {
    "type": "object",
    "properties": {
        "detail": {
            "type": "object",
            "properties": {
                "error": {"type": "string", "description": "Machine-readable code"},
                "message": {"type": "string", "description": "Plain English, safe to show a client"},
            },
        }
    },
}

# Free-text descriptions shown under each operation. Field tables describe the response, because the
# responses are plain dicts rather than Pydantic models.
DESCRIPTIONS = {
    "health": "Returns `ok` with fund counts and the data date. Call it when the app opens to wake the server.",
    "assumptions": "The CAPM settings in use: market proxy, risk-free rate and its source, and the market "
    'premium under each scenario. For the report or an "about our model" page.',
    "risk_levels": """The three risk levels and their limits.

| `key` | `label` | Stocks | Max per fund |
|---|---|---|---|
| `high` | Cautious | 20 to 40% (target 30%) | 40% |
| `mid` | Balanced | 50 to 70% (target 60%) | 35% |
| `low` | Adventurous | 80 to 97% (target 90%) | 35% |

`key` names the risk aversion, so `high` is Cautious. Requests accept the key or the label.""",
    "personas": "Preset client types: `pensioner`, `pre_retiree`, `mid_career`, `young_professional`, "
    "`home_saver`, `values_investor`. Sending `persona` to `/advise` pre-fills `prefill` answers (the "
    "client's own answers win) and adds the persona's `filters`.",
    "risk_questions": """The 8 questions: `horizon`, `withdrawals`, `emergency_fund`, `income` (capacity) and
`drop_reaction`, `range_choice`, `goal`, `experience` (willingness).

| Field | Description |
|---|---|
| `id` | Question id, used as the key in `answers` |
| `group` | `capacity` (can they afford risk) or `willingness` (do they want it) |
| `text` | The question. Wording can be made friendlier; the meaning must stay |
| `why` | Why we ask, for a tooltip |
| `options` | `{value, label}`. Show `label`, send back `value` |""",
    "risk_profile": """Scores answers into a risk level. Partial answers are fine.

Capacity and willingness are scored separately and the more cautious wins. Some answers force a cautious
level (`overrides`); conflicting answers are listed in `contradictions` for the app to raise.

| Field | Description |
|---|---|
| `complete` | `false` until all 8 answers are in |
| `missing_fields`, `next_question` | What to ask next |
| `level`, `label` | `high`/`mid`/`low` and Cautious/Balanced/Adventurous |
| `capacity_score`, `willingness_score` | Internal scores; don't show clients |
| `overrides` | Rules that forced a more cautious level |
| `contradictions` | Conflicting answers to raise with the client |
| `confirmation_text` | What the level means in dollars, ending "Does that feel right?" |
| `errors` | Invalid answers, dropped and asked again |""",
    "etfs": "List the catalogue, filtered. Leveraged and inverse funds are hidden unless "
    "`include_ineligible=true`. The same filter fields go in the `filters` object of `/advise` and `/suggest`.",
    "etf": "One fund's details: issuer, asset class, region, fee, volatility, months of history, look-alike "
    "group and any data warnings.",
    "building_blocks": "The categories suggestions are built from, one fund per block.",
    "suggest": "Suggests a small diversified basket (4 to 10 funds), one per building block, ranked by clean "
    "data, Canadian listing, index fund, full history, fee and size. Each pick has a plain-English `reason`.",
    "optimize": """Mean-variance optimal weights for a basket at a risk level. Expected returns from CAPM,
risk from a Ledoit-Wolf covariance. Long-only, with a per-fund cap and the level's stock range.

| Field | Description |
|---|---|
| `weights` | `{ticker: weight}`, adds to 1 |
| `holdings` | Per fund: name, asset class, weight, amount, expected return, volatility, beta, risk contribution, fee |
| `asset_class_mix` | Share in Equity, Fixed Income, Cash, ... |
| `metrics` | `expected_return`, `volatility`, `sharpe_ratio`, `equity_share`, `bonds_and_cash_share`, `weighted_fee`, `bad_year_return` |
| `explanation` | Plain-English summary for the client |
| `warnings` | Limits reached, stale prices, loosened rules |
| `removed_duplicates` | Look-alike funds dropped: `{ticker, kept, reason}` |
| `suggestions` | Tips, e.g. add a bond fund |
| `data` | Estimation window, risk-free rate, scenario, market premium, data date |
| `outcomes` | As in `POST /simulate` |""",
    "simulate": """Range of outcomes for given weights, from 10,000 simulated paths under two models:
`normal` and `historical` (resampled real months). `headline` uses whichever gives the worse bad year.
`fan_chart` has one entry per year (5th, 25th, 50th, 75th and 95th percentile values).""",
    "backtest": "Walk-forward test: trains on 36 months, rebalances every 3 months, tests December 2024 to "
    "October 2026. Compares the optimizer with a 60/40 portfolio (XIC, XAW, ZAG), VBAL and equal weights. "
    "Always show `caveat` with the chart.",
    "frontier": "Points on the efficient frontier for a risk vs return chart, where each risk level lands, "
    "and each fund's own expected return and volatility.",
    "scenarios": "The same basket under scenario (a) a long-run 5% market premium and (b) the premium the "
    "market earned in 2021 to 2026 (about 9.3%). For the report, not the app.",
    "advise": """**The main endpoint.** Answers, risk level, basket and portfolio in one call.

- Answers incomplete: `status` is `needs_more_info`, with `next_question`. Show it, add the answer, call again.
- Answers complete: `status` is `ok`, with `risk_profile`, `selection`, `portfolio` and `disclaimer`.

`selection.source` is `suggested`, or `client` when `tickers` is sent. Sending `tickers` replaces the
suggestion, so send the full list (at least 2; keep to 10 or fewer).

What to show clients: `risk_profile.label`, `confirmation_text`, `overrides`, `contradictions`,
`selection.picks[].reason`, `portfolio.holdings`, `asset_class_mix`, `explanation`, `warnings`,
`outcomes.headline.text` and `disclaimer`. Scores, `sharpe_ratio`, `beta` and `data` are internal.""",
    "learn": "The 10 ETF education topics from the Task 1 teaching note.",
    "learn_topic": "One topic. `body` is Markdown; `live_examples` are sentences built from the current data.",
}

# Which captured errors each operation can return, beyond the standard validation error.
ERRORS = {
    "etf": {404: ["error_etf"]},
    "learn_topic": {404: ["error_topic"]},
    "suggest": {422: ["error_risk_level"]},
    "optimize": {422: ["error_unknown_ticker", "error_leveraged", "error_risk_level"]},
    "advise": {422: ["error_unknown_ticker", "error_leveraged"]},
    "simulate": {422: ["error_weights"]},
    "backtest": {422: ["error_risk_level"]},
    "frontier": {422: ["error_unknown_ticker", "error_risk_level"]},
    "scenarios": {422: ["error_risk_level"]},
}

# Extra named response examples for operations with more than one response shape.
ALTERNATIVES = {
    "advise": [("advise", "Complete: portfolio"), ("advise_partial", "Incomplete: next question")],
    "risk_profile": [("risk_profile", "Complete, with a contradiction"), ("risk_profile_partial", "Incomplete")],
}


def _example(name: str):
    return EXAMPLES.get(name, {}).get("response")


def docs(name: str) -> dict:
    """Keyword arguments for a route decorator: description, response examples, request example."""
    out: dict = {"description": DESCRIPTIONS.get(name, "")}
    if name in ALTERNATIVES:
        content = {
            "examples": {key: {"summary": summary, "value": _example(key)} for key, summary in ALTERNATIVES[name]}
        }
    else:
        content = {"example": _example(name)}
    responses: dict = {200: {"description": "Successful response", "content": {"application/json": content}}}
    for status, keys in ERRORS.get(name, {}).items():
        responses[status] = {
            "description": "Not found" if status == 404 else "Invalid request",
            "content": {
                "application/json": {
                    "schema": ERROR_SCHEMA,
                    "examples": {k.removeprefix("error_"): {"value": _example(k)} for k in keys},
                }
            },
        }
    out["responses"] = responses
    request = EXAMPLES.get(name, {}).get("request")
    if request is not None:
        out["openapi_extra"] = {"requestBody": {"content": {"application/json": {"example": request}}}}
    return out
