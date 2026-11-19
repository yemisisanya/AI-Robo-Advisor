"""Capture real responses from the API and save them as OpenAPI examples.

python -m scripts.capture_examples

Each request below is sent to the app in-process. Long lists are trimmed so the Swagger page stays
readable, and floats are rounded. The result goes to app/api/openapi_examples.json, which
app/api/docs.py reads when it builds the spec. Re-run this after changing the data or the model, then
run scripts/export_openapi.py.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

OUT = Path(__file__).resolve().parent.parent / "app" / "api" / "openapi_examples.json"

ANSWERS = {
    "horizon": "7to15",
    "withdrawals": "none",
    "emergency_fund": "gte3m",
    "income": "steady",
    "drop_reaction": "hold",
    "range_choice": "b",
    "goal": "balanced",
    "experience": "some",
}
CONTRADICTORY = {**ANSWERS, "horizon": "gt15", "drop_reaction": "sell_all", "range_choice": "d", "goal": "growth"}
BASKET = ["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"]
WEIGHTS = {"XIC.TO": 0.25, "XAW.TO": 0.35, "ZAG.TO": 0.40}

# name: (method, path, request body or None)
REQUESTS = {
    "health": ("GET", "/health", None),
    "assumptions": ("GET", "/assumptions", None),
    "risk_levels": ("GET", "/risk-levels", None),
    "personas": ("GET", "/personas", None),
    "risk_questions": ("GET", "/risk-questions", None),
    "risk_profile": ("POST", "/risk-profile", {"answers": CONTRADICTORY}),
    "risk_profile_partial": ("POST", "/risk-profile", {"answers": {"horizon": "7to15"}}),
    "etfs": ("GET", "/etfs?esg_only=true&asset_classes=Equity", None),
    "etf": ("GET", "/etfs/XIC", None),
    "building_blocks": ("GET", "/building-blocks", None),
    "suggest": ("POST", "/suggest", {"risk_level": "cautious", "persona": "pensioner"}),
    "optimize": ("POST", "/optimize", {"tickers": BASKET, "risk_level": "balanced", "amount": 10000}),
    "simulate": ("POST", "/simulate", {"weights": WEIGHTS, "years": 5, "amount": 10000}),
    "backtest": ("POST", "/backtest", {"risk_level": "balanced"}),
    "frontier": ("POST", "/frontier", {"tickers": BASKET, "risk_level": "balanced", "points": 5}),
    "scenarios": ("POST", "/scenarios", {"risk_level": "balanced"}),
    "advise": ("POST", "/advise", {"answers": ANSWERS, "amount": 10000}),
    "advise_partial": ("POST", "/advise", {"answers": {"horizon": "7to15"}}),
    "learn": ("GET", "/learn", None),
    "learn_topic": ("GET", "/learn/what-is-an-etf", None),
    # Errors
    "error_unknown_ticker": ("POST", "/optimize", {"tickers": ["XIC", "NOPE"], "risk_level": "balanced"}),
    "error_leveraged": ("POST", "/optimize", {"tickers": ["XIC", "AGQ"], "risk_level": "balanced"}),
    "error_risk_level": ("POST", "/optimize", {"tickers": ["XIC", "XAW"], "risk_level": "wild"}),
    "error_weights": ("POST", "/simulate", {"weights": {"XIC.TO": 0.5, "XAW.TO": 0.2}}),
    "error_etf": ("GET", "/etfs/NOPE", None),
    "error_topic": ("GET", "/learn/nope", None),
}

# Keep this many items of each long list.
TRIM = {
    "holdings": 2,
    "picks": 2,
    "fan_chart": 2,
    "growth_of_10000": 3,
    "rebalances": 1,
    "etfs": 1,
    "points": 3,
    "funds": 2,
    "live_examples": 2,
}


def tidy(value, key: str | None = None):
    """Round floats and trim long lists, recursively."""
    if isinstance(value, float):
        return round(value, 4) if abs(value) < 100 else round(value, 2)
    if isinstance(value, dict):
        return {k: tidy(v, k) for k, v in value.items()}
    if isinstance(value, list):
        keep = TRIM.get(key or "")
        items = value[:keep] if keep else value
        return [tidy(v) for v in items]
    if isinstance(value, str) and key == "body" and len(value) > 400:
        return value[:400].rsplit(" ", 1)[0] + " ..."
    return value


def main() -> None:
    examples = {}
    with TestClient(app) as client:
        for name, (method, path, body) in REQUESTS.items():
            response = client.request(method, path, json=body)
            data = response.json()
            # Questionnaire and persona lists: one item is enough to show the shape.
            if name in {"risk_questions", "personas", "learn"}:
                data = data[:2]
            examples[name] = {"status": response.status_code, "request": body, "response": tidy(data)}
    OUT.write_text(json.dumps(examples, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {len(examples)} examples to {OUT}")


if __name__ == "__main__":
    main()
