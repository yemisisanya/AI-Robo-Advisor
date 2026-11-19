"""Covariance and expected returns are valid (team rule 4) and follow CAPM."""

import numpy as np
import pytest

from app.config import settings
from app.core.estimation import EstimationError, estimate, ledoit_wolf, validate_covariance


def test_random_baskets_give_valid_matrices(data):
    rng = np.random.default_rng(0)
    eligible = [t for t in data.eligible if data.funds.loc[t, "n_months"] >= 48]
    for _ in range(50):
        basket = list(rng.choice(eligible, size=rng.integers(3, 12), replace=False))
        est = estimate(data, basket)
        validate_covariance(est.cov)
        assert est.months_used >= settings.min_common_months


def test_ledoit_wolf_handles_more_funds_than_months():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(20, 40))  # 20 months, 40 funds: sample cov is singular
    shrunk = ledoit_wolf(x)
    assert np.linalg.eigvalsh(shrunk).min() > 0


def test_capm_betas(data):
    est = estimate(data, ["XAW.TO", "CASH.TO", "ZAG.TO", "XQQ.TO"])
    beta = dict(zip(est.tickers, est.betas, strict=True))
    assert beta["XAW.TO"] == pytest.approx(1.0, abs=1e-9)  # the market proxy itself
    assert abs(beta["CASH.TO"]) < 0.05
    assert beta["XQQ.TO"] > 1.2 > beta["ZAG.TO"]


def test_expected_return_formula(data):
    est = estimate(data, ["XAW.TO", "ZAG.TO"])
    expected = data.risk_free_rate() + est.betas * settings.market_premium
    assert np.allclose(est.mu, expected)
    assert est.scenario == "long_run" and est.market_premium == settings.market_premium


def test_historical_scenario_uses_measured_premium(data):
    est = estimate(data, ["XAW.TO", "ZAG.TO"], scenario="historical")
    measured = float((data.returns["XAW.TO"] - data.rf_monthly).loc[est.window_returns.index].mean() * 12)
    assert est.market_premium == pytest.approx(measured)
    assert 0.08 < est.market_premium < 0.11
    assert est.mu[0] > estimate(data, ["XAW.TO", "ZAG.TO"]).mu[0]


def test_unknown_scenario_is_rejected(data):
    with pytest.raises(EstimationError):
        estimate(data, ["XAW.TO", "ZAG.TO"], scenario="optimistic")


def test_full_history_baskets_use_all_60_months(data):
    # The T-bill series covers every month, so CASH.TO's shorter history no longer trims the window.
    assert estimate(data, ["XIC.TO", "ZAG.TO"]).months_used == 60


def test_short_shared_history_is_rejected(data):
    # SMAX.TO has exactly 36 months; FEQT.NE is missing three months inside that window.
    with pytest.raises(EstimationError):
        estimate(data, ["SMAX.TO", "FEQT.NE"])


def test_as_of_never_looks_ahead(data):
    cutoff = data.returns.index[40]
    est = estimate(data, ["XIC.TO", "ZAG.TO"], as_of=cutoff)
    assert est.window_end <= cutoff.strftime("%Y-%m-%d")
