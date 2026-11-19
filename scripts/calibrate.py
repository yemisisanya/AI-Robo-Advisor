"""Calibrate the risk levels and print the numbers to paste into the code.

For each level, take its suggested basket, switch off the equity / cushion guard-rails, and find the
risk aversion (lambda) at which the optimizer lands on the target equity share (30 / 60 / 90%).
Then simulate the calibrated portfolio and print the one-year outcome ranges quoted by the
questionnaire.

Run after changing the data or the CAPM settings:

    python -m scripts.calibrate
"""

from __future__ import annotations

import dataclasses

from scipy.optimize import brentq

from app.core.data import get_market_data
from app.core.estimation import estimate
from app.core.optimizer import optimize
from app.core.profiles import RISK_LEVELS
from app.core.selection import suggest
from app.core.simulate import simulate


def calibrate_lambda(data, level, est) -> float:
    loose = dataclasses.replace(level, equity_min=0.0, equity_max=1.0, min_defensive=0.0)

    def gap(lam: float) -> float:
        return optimize(data, est, dataclasses.replace(loose, risk_aversion=lam)).equity_share - level.target_equity

    return brentq(gap, 1.0, 60.0, xtol=0.05)


def main() -> None:
    data = get_market_data()
    print(f"{'level':<12}{'lambda now':>11}{'calibrated':>11}   basket")
    for level in RISK_LEVELS.values():
        basket = suggest(data, level).tickers
        est = estimate(data, basket)
        try:
            lam = calibrate_lambda(data, level, est)
        except ValueError:
            lam = float("nan")  # target not reachable with this basket's caps
        print(f"{level.label:<12}{level.risk_aversion:>11.2f}{lam:>11.2f}   {', '.join(basket)}")

    print("\nOne-year outcomes for $10,000 at the current settings (paste into app/core/risk.py TYPICAL_RANGES):")
    for level in RISK_LEVELS.values():
        basket = suggest(data, level).tickers
        est = estimate(data, basket)
        w = optimize(data, est, level).weights
        sim = simulate(est, w, years=1)
        r = sim["models"][sim["headline_model"]]["one_year_return"]
        fmt = lambda x: f"${10_000 * (1 + x):,.0f}"
        print(f'    "{level.label}": ("{fmt(r["p25"])}", "{fmt(r["p75"])}", "{fmt(r["p5"])}", "{fmt(r["p95"])}"),')


if __name__ == "__main__":
    main()
