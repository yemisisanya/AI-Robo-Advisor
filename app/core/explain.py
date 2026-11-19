"""Plain-English explanations the chat can read out as-is.

The chat AI should use these lines rather than inventing its own reasons, so every client gets an
explanation that matches what the model actually did.
"""

from __future__ import annotations

from app.core.data import MarketData
from app.core.optimizer import OptimizationResult
from app.core.profiles import RiskLevel


def explain(data: MarketData, result: OptimizationResult, level: RiskLevel) -> list[str]:
    funds = data.funds.loc[result.tickers]
    held = sorted([(t, w) for t, w in zip(result.tickers, result.weights, strict=True) if w > 0], key=lambda x: -x[1])
    lines = [
        f"For a {level.label.lower()} profile, the portfolio holds about {result.equity_share:.0%} in stocks "
        f"and {result.defensive_share:.0%} in bonds and cash.",
        "Largest positions: " + ", ".join(f"{funds.loc[t, 'name']} ({t}) {w:.0%}" for t, w in held[:3]) + ".",
        f"Expected long-run return is about {result.expected_return:.1%} a year, with typical yearly swings "
        f"(volatility) of about {result.volatility:.1%}.",
        f"The average fee across the portfolio is {result.weighted_fee * 100:.2f}% a year, already included "
        "in the returns.",
    ]
    zero = [t for t, w in zip(result.tickers, result.weights, strict=True) if w == 0]
    if zero:
        lines.append(
            "Given 0%: " + ", ".join(zero) + ". For this risk level they did not improve the balance of "
            "return and risk compared with the other funds."
        )
    for r in result.relaxed:
        lines.append(f"Your funds could not meet the usual rule of {r}, so that rule was relaxed.")
    return lines
