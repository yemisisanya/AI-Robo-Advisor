"""The data layer follows the team's rules."""

import numpy as np
import pytest


def test_catalogue_and_returns_line_up(data):
    assert list(data.funds.index) == list(data.returns.columns)
    assert len(data.funds) == 100 and len(data.returns) == 60


def test_only_leveraged_fund_is_ineligible(data):
    ineligible = data.funds.index[~data.funds["eligible"]].tolist()
    assert ineligible == ["AGQ"]


def test_gaps_are_never_filled(data):
    # Rule 1: blanks stay blank. The catalogue's own count of returns must match.
    assert (data.returns.count() == data.funds["n_valid_returns"]).all()
    assert data.returns.isna().sum().sum() > 0


def test_risk_free_rate_is_tbill(data):
    # Latest 3-month T-bill yield (Oct 2026) and the 5-year average from the Bank of Canada file.
    assert data.risk_free_rate() == pytest.approx(0.0253)
    assert data.rf_monthly.mean() * 12 == pytest.approx(0.0314, abs=0.001)


def test_risk_free_uses_previous_month_yield(data):
    # Nov 2021 returns are compared with the Oct 2021 yield (0.13%), so nothing looks ahead.
    assert data.rf_monthly.index[0].strftime("%Y-%m") == "2021-11"
    assert data.rf_monthly.iloc[0] == pytest.approx(0.0013 / 12)
    assert len(data.rf_monthly) == len(data.returns)


def test_lookalike_groups(data):
    g = data.funds["lookalike_group"]
    assert g["VFV.TO"] == g["ZSP.TO"] == g["QUU.TO"]  # all US large caps
    assert g["XIC.TO"] == g["VCN.TO"]
    assert g["VFV.TO"] != g["VSP.TO"]  # hedged twin is a different exposure


def test_equity_exposure_uses_look_through(data):
    assert np.isclose(data.funds.loc["VBAL.TO", "equity_exposure"], 0.615, atol=0.01)
    assert data.funds.loc["ZAG.TO", "equity_exposure"] == 0
    assert data.funds.loc["XRE.TO", "equity_exposure"] == 1


def test_stale_price_flag(data):
    assert data.funds.loc["ZGEQ.NE", "stale_months"] == 2
    assert data.funds.loc["CASH.TO", "stale_months"] == 0  # cash can legitimately return 0


def test_ticker_resolution(data):
    assert data.resolve("xic") == "XIC.TO"
    assert data.resolve("XIC CN") == "XIC.TO"
    assert data.resolve("ZUS/U") == "ZUS-U.TO"
    assert data.resolve("VEA") == "VEA"
    assert data.resolve("NOPE") is None
