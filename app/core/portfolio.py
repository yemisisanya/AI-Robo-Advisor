"""The pipeline shared by /optimize and /advise: check basket -> estimate -> optimize -> explain -> simulate."""

from __future__ import annotations

import numpy as np

from app.core.data import MarketData
from app.core.estimation import SCENARIOS, estimate
from app.core.explain import explain
from app.core.optimizer import optimize
from app.core.profiles import RiskLevel
from app.core.selection import check_basket
from app.core.simulate import simulate


def build_portfolio(
    data: MarketData,
    tickers: list[str],
    level: RiskLevel,
    min_weights: dict[str, float] | None = None,
    years: int = 1,
    amount: float = 10_000.0,
    drop_duplicates: bool = True,
    include_simulation: bool = True,
    scenario: str | None = None,
) -> dict:
    basket = check_basket(data, tickers, level, drop_duplicates=drop_duplicates)
    est = estimate(data, basket.tickers, scenario=scenario)
    result = optimize(data, est, level, min_weights=min_weights)
    funds = data.funds.loc[result.tickers]

    holdings = []
    for i, t in enumerate(result.tickers):
        holdings.append(
            {
                "ticker": t,
                "name": funds.loc[t, "name"],
                "asset_class": funds.loc[t, "asset_class"],
                "weight": round(float(result.weights[i]), 4),
                "amount": round(float(result.weights[i] * amount), 2),
                "expected_return": round(float(est.mu[i]), 4),
                "volatility": round(float(est.vols[i]), 4),
                "beta": round(float(est.betas[i]), 3),
                "risk_contribution": round(float(result.risk_contributions[i]), 4),
                "expense_ratio": float(funds.loc[t, "expense_ratio"]),
            }
        )
    holdings.sort(key=lambda h: -h["weight"])

    mix: dict[str, float] = {}
    for h in holdings:
        mix[h["asset_class"]] = round(mix.get(h["asset_class"], 0.0) + h["weight"], 4)

    warnings = basket.warnings + est.warnings
    warnings += [f"Relaxed rule: {r}." for r in result.relaxed]
    warnings += [f"Limit reached: {b}." for b in result.binding if "per-fund cap" in b]

    out = {
        "risk_level": {"key": level.key, "label": level.label, "risk_aversion": level.risk_aversion},
        "weights": {h["ticker"]: h["weight"] for h in holdings},
        "holdings": holdings,
        "asset_class_mix": dict(sorted(mix.items(), key=lambda kv: -kv[1])),
        "metrics": {
            "expected_return": round(result.expected_return, 4),
            "volatility": round(result.volatility, 4),
            "sharpe_ratio": round(result.sharpe_ratio, 3),
            "equity_share": round(result.equity_share, 4),
            "bonds_and_cash_share": round(result.defensive_share, 4),
            "weighted_fee": round(result.weighted_fee, 5),
            "bad_year_return": round(result.expected_return - 1.645 * result.volatility, 4),
        },
        "explanation": explain(data, result, level),
        "warnings": warnings,
        "removed_duplicates": basket.removed_duplicates,
        "suggestions": basket.suggestions,
        "data": {
            "months_used": est.months_used,
            "window_start": est.window_start,
            "window_end": est.window_end,
            "risk_free_rate": round(est.risk_free_rate, 4),
            "risk_free_source": "3-month Government of Canada T-bill yield (Bank of Canada V122531)",
            "scenario": est.scenario,
            "scenario_label": SCENARIOS[est.scenario],
            "market_premium": round(est.market_premium, 4),
            "data_as_of": data.data_as_of,
        },
    }
    if include_simulation:
        out["outcomes"] = simulate(est, np.asarray(result.weights), years=years, amount=amount)
    return out


def compare_scenarios(data: MarketData, tickers: list[str], level: RiskLevel, amount: float = 10_000.0) -> dict:
    """Same basket and risk level under scenario (a) long-run and (b) historical market premium."""
    out = {}
    for key in SCENARIOS:
        p = build_portfolio(data, tickers, level, amount=amount, include_simulation=False, scenario=key)
        out[key] = {
            "label": SCENARIOS[key],
            "market_premium": p["data"]["market_premium"],
            "weights": p["weights"],
            "metrics": p["metrics"],
        }
    a, b = out["long_run"], out["historical"]
    return {
        "risk_level": level.label,
        "scenarios": out,
        "difference": {
            "expected_return": round(b["metrics"]["expected_return"] - a["metrics"]["expected_return"], 4),
            "equity_share": round(b["metrics"]["equity_share"] - a["metrics"]["equity_share"], 4),
        },
        "note": (
            "Scenario (b) uses the premium the market actually earned over T-bills in 2021 to 2026, an "
            "unusually strong period, so its expected returns are higher and stocks look more attractive."
        ),
    }
