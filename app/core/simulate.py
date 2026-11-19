"""Range of possible outcomes for a portfolio (Monte Carlo).

Two models, and the more cautious one is the headline:

* **Normal**: monthly portfolio returns drawn from a normal distribution with the model's expected
  return and volatility. For fixed weights rebalanced monthly this is exactly what simulating each
  fund with a Cholesky factor of the covariance gives (Session 1, slides 38 to 39), but it needs one
  random draw per month instead of one per fund, so it is much faster.
* **Historical bootstrap**: real months of the portfolio's returns, resampled with replacement and
  re-centred on the model's expected return. This keeps the fat tails of real markets that a normal
  distribution understates.
"""

from __future__ import annotations

import numpy as np

from app.config import settings
from app.core.estimation import Estimates

PERCENTILES = (5, 25, 50, 75, 95)


def _summarise(monthly: np.ndarray, amount: float, years: int) -> dict:
    """``monthly`` is (paths x months) of simple returns."""
    growth = np.cumprod(1.0 + monthly, axis=1)
    one_year = growth[:, 11] - 1.0
    year_ends = growth[:, 11::12] * amount  # value at the end of each year
    fan = [
        {"year": y + 1, **{f"p{p}": float(np.percentile(year_ends[:, y], p)) for p in PERCENTILES}}
        for y in range(year_ends.shape[1])
    ]
    final = year_ends[:, -1]
    return {
        "one_year_return": {f"p{p}": float(np.percentile(one_year, p)) for p in PERCENTILES},
        "chance_of_loss_one_year": float((one_year < 0).mean()),
        "chance_below_start_at_horizon": float((final < amount).mean()),
        "fan_chart": fan,
        "horizon_years": years,
    }


def simulate(
    est: Estimates,
    weights: np.ndarray,
    years: int = 1,
    amount: float = 10_000.0,
    paths: int | None = None,
    seed: int | None = None,
) -> dict:
    years = int(np.clip(years, 1, 40))
    paths = paths or settings.simulation_paths
    rng = np.random.default_rng(settings.simulation_seed if seed is None else seed)
    months = 12 * years

    mean_m = float(weights @ est.mu) / 12
    sd_m = float(np.sqrt(weights @ est.cov @ weights / 12))
    normal = rng.normal(mean_m, sd_m, size=(paths, months))

    history = est.window_returns.to_numpy() @ weights
    history = history - history.mean() + mean_m  # keep the shape, use the model's mean
    boot = rng.choice(history, size=(paths, months), replace=True)

    results = {"normal": _summarise(normal, amount, years), "historical": _summarise(boot, amount, years)}
    headline_model = min(results, key=lambda k: results[k]["one_year_return"]["p5"])
    h = results[headline_model]["one_year_return"]
    return {
        "amount": amount,
        "headline_model": headline_model,
        "headline": {
            "typical_range_one_year": [amount * (1 + h["p5"]), amount * (1 + h["p95"])],
            "bad_year_value": amount * (1 + h["p5"]),
            "chance_of_loss_one_year": results[headline_model]["chance_of_loss_one_year"],
            "text": (
                f"For ${amount:,.0f}, a typical year might end between ${amount * (1 + h['p5']):,.0f} and "
                f"${amount * (1 + h['p95']):,.0f} (90% of simulated years). The chance of losing money "
                f"over one year is about {results[headline_model]['chance_of_loss_one_year']:.0%}."
            ),
        },
        "models": results,
        "paths": paths,
    }
