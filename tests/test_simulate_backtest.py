"""Simulation and backtest outputs are well-formed and honest."""

import numpy as np

from app.core.backtest import backtest
from app.core.estimation import estimate
from app.core.profiles import RISK_LEVELS
from app.core.simulate import simulate


def test_simulation_is_reproducible_and_ordered(data):
    est = estimate(data, ["XIC.TO", "XAW.TO", "ZAG.TO"])
    w = np.array([0.25, 0.35, 0.40])
    a, b = simulate(est, w, years=5), simulate(est, w, years=5)
    assert a == b
    r = a["models"]["normal"]["one_year_return"]
    assert r["p5"] < r["p25"] < r["p50"] < r["p75"] < r["p95"]
    assert len(a["models"]["normal"]["fan_chart"]) == 5
    assert a["headline_model"] in ("normal", "historical")


def test_riskier_portfolio_has_wider_range(data):
    est = estimate(data, ["XQQ.TO", "ZAG.TO"])
    safe = simulate(est, np.array([0.1, 0.9]))["models"]["normal"]["one_year_return"]
    risky = simulate(est, np.array([0.9, 0.1]))["models"]["normal"]["one_year_return"]
    assert (risky["p95"] - risky["p5"]) > (safe["p95"] - safe["p5"])


def test_backtest_is_out_of_sample(data):
    level = RISK_LEVELS["mid"]
    bt = backtest(data, ["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"], level)
    first_test = bt["test_period"]["start"]
    first_rebalance = bt["rebalances"][0]["as_of"]
    assert first_rebalance < first_test  # weights set before the month they earn
    assert {"Optimizer", "Equal weights"} <= set(bt["results"])
    assert bt["test_period"]["months"] >= 20
