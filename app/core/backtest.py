"""Walk-forward backtest: how the strategy would have done on data it had not seen.

* Estimate on everything available up to a rebalance date (at least ``train_months``).
* Hold those weights for the next quarter (rebalanced back to target monthly).
* Step forward one quarter and repeat, so every test month is out of sample.

Benchmarks: a simple 60/40 mix, VBAL (a ready-made balanced fund), and equal weights of the basket.
With 60 months of data the test period is about 24 months, which is short: present results as a
sense-check, not proof (Session 1, slide 50: "the worst ten-year period for any back-test is the
next ten years").
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from app.core.data import MarketData
from app.core.estimation import EstimationError, common_window, estimate, resolve_scenario
from app.core.optimizer import optimize
from app.core.profiles import RiskLevel

BENCHMARKS = {
    "60/40 (XIC, XAW, ZAG)": {"XIC.TO": 0.25, "XAW.TO": 0.35, "ZAG.TO": 0.40},
    "VBAL (balanced fund)": {"VBAL.TO": 1.0},
}


def _metrics(monthly: pd.Series, rf: float) -> dict:
    growth = (1 + monthly).cumprod()
    years = len(monthly) / 12
    ann_ret = float(growth.iloc[-1] ** (1 / years) - 1)
    ann_vol = float(monthly.std(ddof=1) * np.sqrt(12))
    drawdown = float((growth / growth.cummax() - 1).min())
    return {
        "annual_return": ann_ret,
        "annual_volatility": ann_vol,
        "sharpe_ratio": (ann_ret - rf) / ann_vol if ann_vol > 0 else 0.0,
        "max_drawdown": drawdown,
        "total_return": float(growth.iloc[-1] - 1),
        "growth_of_10000": [{"month": d.strftime("%Y-%m"), "value": float(v * 10_000)} for d, v in growth.items()],
    }


def backtest(
    data: MarketData,
    tickers: list[str],
    level: RiskLevel,
    train_months: int = 36,
    rebalance_every: int = 3,
    scenario: str | None = None,
) -> dict:
    return _cached_backtest(data, tuple(tickers), level, train_months, rebalance_every, resolve_scenario(scenario))


@lru_cache(maxsize=256)
def _cached_backtest(
    data: MarketData, tickers: tuple, level: RiskLevel, train_months: int, rebalance_every: int, scenario: str
) -> dict:
    tickers = list(tickers)
    window = common_window(data, tickers)
    if len(window) < train_months + 12:
        raise EstimationError(
            f"A backtest needs at least {train_months + 12} shared months; these funds share {len(window)}."
        )
    dates = window.index
    strategy, weight_log = [], []
    for start in range(train_months, len(dates), rebalance_every):
        as_of = dates[start - 1]  # last month the model may see
        est = estimate(data, tickers, as_of=as_of, scenario=scenario)
        w = optimize(data, est, level).weights
        weight_log.append(
            {"as_of": as_of.strftime("%Y-%m"), "weights": dict(zip(tickers, np.round(w, 4).tolist(), strict=True))}
        )
        hold = window[tickers].iloc[start : start + rebalance_every]
        strategy.append(hold @ w)
    strategy = pd.concat(strategy)
    test_index = strategy.index
    rf = float(data.rf_monthly.loc[test_index].mean() * 12)  # T-bill rate actually earned in the test

    results = {"Optimizer": _metrics(strategy, rf)}
    for name, weights in BENCHMARKS.items():
        cols = list(weights)
        bench = data.returns.loc[test_index, cols] @ np.array(list(weights.values()))  # all full history
        results[name] = _metrics(bench, rf)
    equal = window.loc[test_index, tickers].mean(axis=1)
    results["Equal weights"] = _metrics(equal, rf)

    return {
        "test_period": {
            "start": test_index.min().strftime("%Y-%m"),
            "end": test_index.max().strftime("%Y-%m"),
            "months": len(test_index),
        },
        "train_months": train_months,
        "rebalance_every_months": rebalance_every,
        "scenario": scenario,
        "risk_free_rate": rf,
        "results": results,
        "rebalances": weight_log,
        "caveat": (
            "Out-of-sample test on a short window (about two years). Treat it as a sense-check; "
            "past results do not predict future returns."
        ),
    }
