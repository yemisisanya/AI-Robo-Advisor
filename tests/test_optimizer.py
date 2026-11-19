"""Optimizer results respect every guard-rail and behave sensibly across risk levels."""

import pytest

from app.core.estimation import estimate
from app.core.optimizer import optimize
from app.core.profiles import RISK_LEVELS
from app.core.selection import suggest


@pytest.mark.parametrize("key", ["high", "mid", "low"])
def test_suggested_portfolios_meet_guard_rails(data, key):
    level = RISK_LEVELS[key]
    est = estimate(data, suggest(data, level).tickers)
    r = optimize(data, est, level)
    w = r.weights
    assert w.sum() == pytest.approx(1.0)
    assert (w >= 0).all() and (w <= level.max_weight + 1e-6).all()
    assert level.equity_min - 1e-4 <= r.equity_share <= level.equity_max + 1e-4
    assert r.defensive_share >= level.min_defensive - 1e-4
    assert not r.relaxed


def test_equity_targets_are_hit(data):
    shares = {}
    for key, level in RISK_LEVELS.items():
        est = estimate(data, suggest(data, level).tickers)
        shares[key] = optimize(data, est, level).equity_share
    assert shares["high"] == pytest.approx(0.30, abs=0.05)
    assert shares["mid"] == pytest.approx(0.60, abs=0.05)
    assert shares["low"] == pytest.approx(0.90, abs=0.05)


def test_more_aversion_means_less_risk_on_same_basket(data):
    basket = ["XIC.TO", "XAW.TO", "VEE.TO", "ZAG.TO", "XSTH.TO", "CASH.TO"]
    est = estimate(data, basket)
    vols = [optimize(data, est, RISK_LEVELS[k]).volatility for k in ("low", "mid", "high")]
    assert vols[0] > vols[1] > vols[2]


def test_min_weights_are_respected(data):
    est = estimate(data, ["XIC.TO", "XAW.TO", "ZAG.TO", "CGL.TO"])
    r = optimize(data, est, RISK_LEVELS["mid"], min_weights={"CGL.TO": 0.05})
    assert r.weights[est.tickers.index("CGL.TO")] >= 0.05 - 1e-6


def test_infeasible_rules_are_relaxed_and_reported(data):
    est = estimate(data, ["ZAG.TO", "XSTH.TO", "CASH.TO"])  # bonds only
    r = optimize(data, est, RISK_LEVELS["low"])  # adventurous wants 80%+ stocks
    assert any("stocks" in x for x in r.relaxed)
    assert r.weights.sum() == pytest.approx(1.0)


def test_two_fund_basket_lifts_the_cap(data):
    est = estimate(data, ["XIC.TO", "ZAG.TO"])
    r = optimize(data, est, RISK_LEVELS["mid"])
    assert r.weights.sum() == pytest.approx(1.0)
    assert r.max_weight == 0.5
