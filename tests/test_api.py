"""HTTP contract: status codes, shapes and error messages the chat relies on."""

import pytest

from app.config import settings
from tests.conftest import COMPLETE_ANSWERS


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/assumptions",
        "/risk-levels",
        "/personas",
        "/risk-questions",
        "/building-blocks",
        "/learn",
        "/learn/how-etfs-work",
        "/etfs",
        "/etfs/xic",
    ],
)
def test_get_endpoints(client, path):
    assert client.get(path).status_code == 200


def test_etfs_filters(client):
    r = client.get("/etfs", params={"asset_classes": "Cash"}).json()
    assert r["count"] == 2
    assert client.get("/etfs", params={"include_ineligible": True}).json()["count"] == 100


def test_advise_asks_for_missing_answers(client):
    r = client.post("/advise", json={"answers": {"horizon": "gt15"}}).json()
    assert r["status"] == "needs_more_info" and r["next_question"]["id"] == "withdrawals"


def test_advise_full_flow(client):
    r = client.post("/advise", json={"answers": COMPLETE_ANSWERS, "amount": 25000}).json()
    assert r["status"] == "ok"
    p = r["portfolio"]
    assert abs(sum(p["weights"].values()) - 1) < 1e-3
    assert sum(h["amount"] for h in p["holdings"]) == pytest.approx(25000, abs=1)
    assert p["explanation"] and p["outcomes"]["headline"]["text"]
    assert r["selection"]["source"] == "suggested"


def test_advise_with_client_tickers(client):
    r = client.post("/advise", json={"risk_level": "balanced", "tickers": ["XIC", "XAW", "ZAG"]}).json()
    assert r["selection"]["source"] == "client"
    assert set(r["portfolio"]["weights"]) == {"XIC.TO", "XAW.TO", "ZAG.TO"}


def test_optimize_and_simulate(client):
    r = client.post("/optimize", json={"tickers": ["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"], "risk_level": "cautious"})
    assert r.status_code == 200
    s = client.post("/simulate", json={"weights": r.json()["weights"], "years": 3})
    assert s.status_code == 200 and len(s.json()["models"]["normal"]["fan_chart"]) == 3


@pytest.mark.parametrize(
    "body,code",
    [
        ({"tickers": ["XIC", "AGQ"], "risk_level": "balanced"}, "invalid_basket"),
        ({"tickers": ["XIC", "NOPE"], "risk_level": "balanced"}, "invalid_basket"),
        ({"tickers": ["SMAX", "FEQT", "ZAG"], "risk_level": "balanced"}, "not_enough_data"),
        ({"tickers": ["XIC", "ZAG"], "risk_level": "wild"}, "invalid_risk_level"),
    ],
)
def test_optimize_errors(client, body, code):
    r = client.post("/optimize", json=body)
    assert r.status_code == 422 and r.json()["detail"]["error"] == code


def test_simulate_rejects_bad_weights(client):
    r = client.post("/simulate", json={"weights": {"XIC.TO": 0.5, "ZAG.TO": 0.2}})
    assert r.status_code == 422


def test_backtest_and_frontier(client):
    assert client.post("/backtest", json={"risk_level": "balanced"}).status_code == 200
    f = client.post("/frontier", json={"tickers": ["XIC", "XAW", "ZAG", "CASH"]}).json()
    assert set(f["risk_levels"]) == {"Cautious", "Balanced", "Adventurous"}


def test_scenario_comparison(client):
    r = client.post("/scenarios", json={"risk_level": "balanced"}).json()
    a, b = r["scenarios"]["long_run"], r["scenarios"]["historical"]
    assert a["market_premium"] == 0.05 and b["market_premium"] > 0.08
    assert b["metrics"]["expected_return"] > a["metrics"]["expected_return"]
    o = client.post(
        "/optimize", json={"tickers": ["XIC", "XAW", "ZAG"], "risk_level": "balanced", "scenario": "historical"}
    )
    assert o.json()["data"]["scenario"] == "historical"
    bad = client.post("/optimize", json={"tickers": ["XIC", "XAW"], "risk_level": "balanced", "scenario": "nope"})
    assert bad.status_code == 422


def test_assumptions_report_tbill(client):
    a = client.get("/assumptions").json()
    assert "T-bill" in a["risk_free_source"] and a["risk_free_rate"] == 0.0253


def test_unknown_topic_and_ticker(client):
    assert client.get("/learn/nope").status_code == 404
    assert client.get("/etfs/NOPE").status_code == 404


def test_api_key_is_enforced_when_set(client):
    object.__setattr__(settings, "api_key", "secret")
    try:
        assert client.get("/health").status_code == 401
        assert client.get("/health", headers={"X-API-Key": "secret"}).status_code == 200
    finally:
        object.__setattr__(settings, "api_key", "")


def test_root_redirects_to_swagger(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/docs"
    assert client.get("/docs").status_code == 200
