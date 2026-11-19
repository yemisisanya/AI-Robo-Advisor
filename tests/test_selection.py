"""Filters, suggestions and basket checks."""

import pytest

from app.core.profiles import RISK_LEVELS
from app.core.selection import BasketError, FundFilters, apply_filters, check_basket, suggest


def test_filters(data):
    f = data.funds[data.funds["eligible"]]
    assert apply_filters(f, FundFilters(cad_only=True))["trading_ccy"].eq("CAD").all()
    assert apply_filters(f, FundFilters(max_fee=0.001))["expense_ratio"].le(0.001).all()
    esg = apply_filters(f, FundFilters(esg_only=True))
    assert len(esg) > 0 and esg["strategy_tags"].str.contains("ESG").all()
    canada = apply_filters(f, FundFilters(regions=["Canada"]))
    assert "ZAG.TO" in canada.index  # 'Canada (likely)' counts as Canada


@pytest.mark.parametrize("key", ["high", "mid", "low"])
def test_suggestions_are_small_eligible_and_distinct(data, key):
    s = suggest(data, RISK_LEVELS[key])
    assert 4 <= len(s.tickers) <= 10
    funds = data.funds.loc[s.tickers]
    assert funds["eligible"].all()
    assert funds["lookalike_group"].is_unique


def test_suggestions_prefer_canadian_listings(data):
    s = suggest(data, RISK_LEVELS["mid"])
    assert data.funds.loc[s.tickers, "listing_exchange"].eq("CN").all()


def test_filters_flow_into_suggestions(data):
    s = suggest(data, RISK_LEVELS["mid"], filters=FundFilters(passive_only=True))
    assert data.funds.loc[s.tickers, "management_style"].str.startswith("Passive").all()


def test_check_basket_drops_duplicates(data):
    c = check_basket(data, ["VFV.TO", "ZSP.TO", "ZAG.TO"], RISK_LEVELS["mid"])
    assert c.tickers == ["VFV.TO", "ZAG.TO"]
    assert c.removed_duplicates[0]["ticker"] == "ZSP.TO"


def test_check_basket_rejects_bad_input(data):
    with pytest.raises(BasketError):
        check_basket(data, ["XIC.TO", "NOPE"], RISK_LEVELS["mid"])
    with pytest.raises(BasketError):
        check_basket(data, ["XIC.TO", "AGQ"], RISK_LEVELS["mid"])
    with pytest.raises(BasketError):
        check_basket(data, ["XIC.TO", "VCN.TO"], RISK_LEVELS["mid"])  # same fund twice, effectively


def test_check_basket_suggests_missing_bonds(data):
    c = check_basket(data, ["XIC.TO", "XAW.TO"], RISK_LEVELS["high"])
    assert any("bond" in s for s in c.suggestions)
