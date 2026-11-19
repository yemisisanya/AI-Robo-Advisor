"""Turn a basket of tickers into the two optimizer inputs: expected returns and covariance.

Method (see docs/methodology.md):

1. **Common window.** Keep only the months where every fund in the basket and the market proxy
   have a return. No gap is ever filled. (The T-bill risk-free series covers every month.)
2. **Covariance.** Ledoit-Wolf shrinkage of the sample covariance over that window, annualised.
   Shrinkage keeps the matrix well-conditioned even with few months or near-duplicate funds.
3. **Validation.** The matrix must be symmetric, finite and positive semidefinite.
4. **Expected returns.** CAPM: ``E[r] = rf + beta * market_premium``. Beta comes from monthly
   returns in excess of the T-bill rate over the same window. Two premium scenarios:
   (a) ``long_run``: an assumed long-run premium (default 5%);
   (b) ``historical``: the premium the market actually earned over T-bills in the window (~9%).
   Optionally blended with each fund's historical mean.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from app.config import settings
from app.core.data import MarketData

SCENARIOS = {
    "long_run": "Scenario (a): long-run market premium",
    "historical": "Scenario (b): market premium measured over the data window",
}


class EstimationError(ValueError):
    """Raised when a basket cannot be estimated (too little shared history, invalid matrix)."""


@dataclass
class Estimates:
    tickers: list[str]
    mu: np.ndarray  # expected annual return per fund
    cov: np.ndarray  # annual covariance matrix
    betas: np.ndarray  # CAPM beta per fund
    window_returns: pd.DataFrame  # the monthly returns used (common window), for simulation
    months_used: int
    window_start: str
    window_end: str
    risk_free_rate: float
    scenario: str = "long_run"
    market_premium: float = 0.05
    warnings: list[str] = field(default_factory=list)

    @property
    def vols(self) -> np.ndarray:
        return np.sqrt(np.diag(self.cov))


def ledoit_wolf(returns: np.ndarray) -> np.ndarray:
    """Ledoit & Wolf (2004) shrinkage towards a scaled identity matrix.

    ``returns`` is (months x funds). Returns the shrunk monthly covariance. Implemented directly
    (about 10 lines) to avoid a scikit-learn dependency.
    """
    x = returns - returns.mean(axis=0)
    n, p = x.shape
    sample = x.T @ x / n
    target_scale = np.trace(sample) / p
    target = target_scale * np.eye(p)
    d2 = np.linalg.norm(sample - target, "fro") ** 2  # distance of sample from target
    # Average squared distance of each month's outer product from the sample covariance.
    row_norms_sq = np.einsum("ij,ij->i", x, x) ** 2
    b2 = (row_norms_sq.sum() / n - np.linalg.norm(sample, "fro") ** 2) / n
    shrinkage = 0.0 if d2 == 0 else float(np.clip(b2 / d2, 0.0, 1.0))
    return shrinkage * target + (1.0 - shrinkage) * sample


def validate_covariance(cov: np.ndarray) -> None:
    """Rule 4 from the team: symmetric, finite, positive semidefinite."""
    if not np.all(np.isfinite(cov)):
        raise EstimationError("Covariance matrix contains non-finite values.")
    if not np.allclose(cov, cov.T, atol=1e-12):
        raise EstimationError("Covariance matrix is not symmetric.")
    min_eig = float(np.linalg.eigvalsh(cov).min())
    if min_eig < -settings.psd_tolerance:
        raise EstimationError(f"Covariance matrix is not positive semidefinite (min eigenvalue {min_eig:.2e}).")


def common_window(data: MarketData, tickers: list[str]) -> pd.DataFrame:
    """Monthly returns for the basket plus the market proxy, complete rows only."""
    extra = [settings.market_proxy] if settings.market_proxy not in tickers else []
    return data.returns[tickers + extra].dropna()


def resolve_scenario(scenario: str | None) -> str:
    key = (scenario or settings.default_scenario).strip().lower()
    if key not in SCENARIOS:
        raise EstimationError(f"Unknown scenario '{scenario}'. Use one of: {', '.join(SCENARIOS)}.")
    return key


def estimate(
    data: MarketData, tickers: list[str], as_of: pd.Timestamp | None = None, scenario: str | None = None
) -> Estimates:
    """Build expected returns and covariance for ``tickers``.

    ``as_of`` limits the data to months up to that date (used by the walk-forward backtest so it
    never looks ahead). ``scenario`` picks the market premium: 'long_run' or 'historical'.
    """
    scenario = resolve_scenario(scenario)
    if len(tickers) < 1:
        raise EstimationError("No funds to estimate.")
    window = common_window(data, tickers)
    if as_of is not None:
        window = window.loc[:as_of]
    months = len(window)
    if months < settings.min_common_months:
        shortest = data.funds.loc[tickers, "n_months"].sort_values().head(3)
        names = ", ".join(f"{t} ({n} months)" for t, n in shortest.items())
        raise EstimationError(
            f"These funds share only {months} months of history; at least "
            f"{settings.min_common_months} are needed. Shortest histories: {names}."
        )

    basket = window[tickers].to_numpy()
    cov = ledoit_wolf(basket) * 12
    validate_covariance(cov)

    rf_monthly = data.rf_monthly.loc[window.index].to_numpy()
    mkt_excess = window[settings.market_proxy].to_numpy() - rf_monthly
    fund_excess = basket - rf_monthly[:, None]
    mkt_var = mkt_excess.var(ddof=1)
    betas = ((fund_excess - fund_excess.mean(0)) * (mkt_excess - mkt_excess.mean())[:, None]).sum(0) / (
        (months - 1) * mkt_var
    )

    rf = data.risk_free_rate(as_of=window.index.max(), window=window.index)
    premium = settings.market_premium if scenario == "long_run" else float(mkt_excess.mean() * 12)
    mu_capm = rf + betas * premium
    mu_hist = basket.mean(axis=0) * 12
    w = settings.history_blend
    mu = (1 - w) * mu_capm + w * mu_hist

    warnings = []
    short = data.funds.loc[tickers, "n_months"]
    if months < settings.short_history_months:
        cutters = short[short == short.min()].index.tolist()
        warnings.append(
            f"Estimates use only {months} shared months because of {', '.join(cutters)}. Results are less reliable."
        )

    return Estimates(
        tickers=list(tickers),
        mu=mu,
        cov=cov,
        betas=betas,
        window_returns=window[tickers],
        months_used=months,
        window_start=window.index.min().strftime("%Y-%m-%d"),
        window_end=window.index.max().strftime("%Y-%m-%d"),
        risk_free_rate=rf,
        scenario=scenario,
        market_premium=premium,
        warnings=warnings,
    )
