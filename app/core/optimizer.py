"""Constrained mean-variance optimizer.

For the funds in a basket, solve

    maximise    w'mu - (lambda / 2) * w' Sigma w           (quadratic utility, Session 1 slide 42)
    subject to  sum(w) = 1, lower_i <= w_i <= max_weight    (fully invested, no short selling)
                equity_min <= e'w <= equity_max             (stock share, look-through for balanced funds)
                d'w >= min_defensive                        (bonds + cash cushion)
                caps on commodities, real estate, sector / theme funds

lambda and the guard-rails come from the client's risk level (app/core/profiles.py).

If the basket cannot satisfy every guard-rail (for example a growth client who picked only bond
funds), the least important ones are relaxed in a fixed order and each relaxation is reported
as a warning, so the chat can explain it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linprog, minimize

from app.core.data import MarketData
from app.core.estimation import Estimates
from app.core.profiles import RiskLevel


class OptimizationError(RuntimeError):
    pass


@dataclass
class Constraint:
    """One linear guard-rail: ``coef @ w >= rhs`` (caps are written as ``-coef @ w >= -cap``)."""

    name: str
    coef: np.ndarray
    rhs: float
    describe: str


@dataclass
class OptimizationResult:
    tickers: list[str]
    weights: np.ndarray
    expected_return: float
    volatility: float
    sharpe_ratio: float
    equity_share: float
    defensive_share: float
    weighted_fee: float
    risk_contributions: np.ndarray
    risk_aversion: float
    relaxed: list[str] = field(default_factory=list)
    binding: list[str] = field(default_factory=list)
    max_weight: float = 1.0


def build_constraints(data: MarketData, tickers: list[str], level: RiskLevel) -> list[Constraint]:
    funds = data.funds.loc[tickers]
    e = funds["equity_exposure"].to_numpy(float)
    d = funds["defensive_exposure"].to_numpy(float)
    commodity = funds["group"].eq("commodity").to_numpy(float)
    real_estate = funds["group"].eq("real_estate").to_numpy(float)
    sector = funds["is_sector_theme"].to_numpy(float)
    cash = funds["group"].eq("cash").to_numpy(float)
    pct = lambda x: f"{x:.0%}"
    # Order matters: the list is relaxed from the END (least important last).
    return [
        Constraint("min_defensive", d, level.min_defensive, f"at least {pct(level.min_defensive)} in bonds and cash"),
        Constraint("equity_min", e, level.equity_min, f"at least {pct(level.equity_min)} in stocks"),
        Constraint("equity_max", -e, -level.equity_max, f"at most {pct(level.equity_max)} in stocks"),
        Constraint(
            "max_real_estate",
            -real_estate,
            -level.max_real_estate,
            f"at most {pct(level.max_real_estate)} in real estate",
        ),
        Constraint(
            "max_commodity", -commodity, -level.max_commodity, f"at most {pct(level.max_commodity)} in commodities"
        ),
        Constraint(
            "max_sector_theme",
            -sector,
            -level.max_sector_theme,
            f"at most {pct(level.max_sector_theme)} in sector and theme funds",
        ),
        Constraint("max_cash", -cash, -level.max_cash, f"at most {pct(level.max_cash)} in cash"),
    ]


def _feasible_point(n: int, lower: np.ndarray, upper: float, cons: list[Constraint]) -> np.ndarray | None:
    """Any weights that satisfy every constraint (linear programme), or None if impossible."""
    a_ub = np.array([-c.coef for c in cons]) if cons else None
    b_ub = np.array([-c.rhs for c in cons]) if cons else None
    res = linprog(
        c=np.zeros(n),
        A_ub=a_ub,
        b_ub=b_ub,
        A_eq=np.ones((1, n)),
        b_eq=[1.0],
        bounds=[(lo, upper) for lo in lower],
        method="highs",
    )
    return res.x if res.status == 0 else None


def _relax_until_feasible(
    n: int, lower: np.ndarray, upper: float, cons: list[Constraint]
) -> tuple[list[Constraint], list[str]]:
    """Drop the fewest, least important guard-rails needed to make the basket feasible.

    Guard-rails are dropped from the end of the list until a solution exists, then each dropped one
    is tried again (most important first) and kept if the basket can still meet it.
    """
    if _feasible_point(n, lower, upper, cons) is not None:
        return cons, []
    kept, dropped = list(cons), []
    while kept and _feasible_point(n, lower, upper, kept) is None:
        dropped.insert(0, kept.pop())
    for c in list(dropped):
        if _feasible_point(n, lower, upper, kept + [c]) is not None:
            kept.append(c)
            dropped.remove(c)
    return kept, [c.describe for c in dropped]


def optimize(
    data: MarketData, est: Estimates, level: RiskLevel, min_weights: dict[str, float] | None = None
) -> OptimizationResult:
    """Optimal weights for the basket in ``est`` at the client's risk level.

    ``min_weights``: funds the client insists on, with a minimum weight each (e.g. 0.05).
    """
    tickers, mu, cov = est.tickers, est.mu, est.cov
    n = len(tickers)
    max_w = max(level.max_weight, 1.0 / n)  # a 2-fund basket can't respect a 35% cap
    lower = np.array([(min_weights or {}).get(t, 0.0) for t in tickers])
    if lower.sum() > 1:
        raise OptimizationError("Minimum weights add up to more than 100%.")

    # A cap on a group the basket doesn't hold is always met; leave it out. (A minimum on such a
    # group can never be met, so it stays and gets reported as relaxed.)
    cons = [c for c in build_constraints(data, tickers, level) if np.any(c.coef) or c.rhs > 0]
    cons, relaxed = _relax_until_feasible(n, lower, max_w, cons)
    start = _feasible_point(n, lower, max_w, cons)
    if start is None:  # only bounds left and still infeasible
        max_w = 1.0
        start = _feasible_point(n, lower, max_w, cons)
        if start is None:
            raise OptimizationError("No valid portfolio exists for these funds and minimum weights.")

    lam = level.risk_aversion
    objective = lambda w: -(w @ mu - 0.5 * lam * w @ cov @ w)
    gradient = lambda w: -(mu - lam * cov @ w)
    scipy_cons = [{"type": "eq", "fun": lambda w: w.sum() - 1.0, "jac": lambda w: np.ones(n)}]
    for c in cons:
        scipy_cons.append({"type": "ineq", "fun": (lambda w, c=c: c.coef @ w - c.rhs), "jac": (lambda w, c=c: c.coef)})
    res = minimize(
        objective,
        start,
        jac=gradient,
        method="SLSQP",
        bounds=[(lo, max_w) for lo in lower],
        constraints=scipy_cons,
        options={"ftol": 1e-12, "maxiter": 300},
    )
    w = res.x if res.success else start  # fall back to the feasible point, never fail silently
    w = np.clip(w, lower, max_w)
    w[w < 1e-4] = 0.0
    w = w / w.sum()

    funds = data.funds.loc[tickers]
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w
    binding = [c.describe for c in cons if abs(c.coef @ w - c.rhs) < 1e-4]
    binding += [
        f"{t} is at the {max_w:.0%} per-fund cap"
        for t, x in zip(tickers, w, strict=True)
        if max_w < 1 and x >= max_w - 1e-4
    ]

    return OptimizationResult(
        tickers=list(tickers),
        weights=w,
        expected_return=ret,
        volatility=vol,
        sharpe_ratio=(ret - est.risk_free_rate) / vol if vol > 0 else 0.0,
        equity_share=float(w @ funds["equity_exposure"].to_numpy(float)),
        defensive_share=float(w @ funds["defensive_exposure"].to_numpy(float)),
        weighted_fee=float(w @ funds["expense_ratio"].to_numpy(float)),
        risk_contributions=w * marginal / vol**2 if vol > 0 else np.zeros(n),
        risk_aversion=lam,
        relaxed=relaxed,
        binding=binding,
        max_weight=max_w,
    )


def efficient_frontier(est: Estimates, max_weight: float, points: int = 25) -> list[dict]:
    """Risk / return pairs across a range of risk aversion, for charting (bounds only)."""
    n = len(est.tickers)
    max_w = max(max_weight, 1.0 / n)
    out, start = [], np.full(n, 1.0 / n)
    for lam in np.geomspace(0.5, 100, points):
        res = minimize(
            lambda w, lam=lam: -(w @ est.mu - 0.5 * lam * w @ est.cov @ w),
            start,
            jac=lambda w, lam=lam: -(est.mu - lam * est.cov @ w),
            method="SLSQP",
            bounds=[(0, max_w)] * n,
            constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
        )
        w = np.clip(res.x, 0, max_w)
        w /= w.sum()
        start = w
        out.append(
            {
                "risk_aversion": round(float(lam), 3),
                "expected_return": float(w @ est.mu),
                "volatility": float(np.sqrt(w @ est.cov @ w)),
            }
        )
    return sorted(out, key=lambda p: p["volatility"])
