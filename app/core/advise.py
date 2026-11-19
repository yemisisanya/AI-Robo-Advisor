"""One-call flow for the chat: answers -> risk level -> suggested basket -> portfolio -> outcomes.

The chat sends whatever it has learned so far. If answers are missing, the response says which
question to ask next and nothing else is computed. Once the questionnaire is complete, the full
recommendation comes back in the same call.
"""

from __future__ import annotations

from app.core.data import MarketData
from app.core.portfolio import build_portfolio
from app.core.profiles import RISK_LEVELS, resolve_level
from app.core.risk import assess
from app.core.selection import FundFilters, suggest

# Planning horizon used for the outcome fan chart when the client gives no number of years.
HORIZON_YEARS = {"lt3": 2, "3to7": 5, "7to15": 10, "gt15": 20}


def advise(
    data: MarketData,
    answers: dict | None = None,
    persona: str | None = None,
    filters: FundFilters | None = None,
    tickers: list[str] | None = None,
    client_adjustment: str | None = None,
    risk_level: str | None = None,
    years: int | None = None,
    amount: float = 10_000.0,
    scenario: str | None = None,
) -> dict:
    """``risk_level`` skips the questionnaire (for testing or when the client already knows)."""
    if risk_level:
        level = resolve_level(risk_level)
        assessment = None
    else:
        assessment = assess(answers, persona=persona, client_adjustment=client_adjustment)
        if not assessment.complete:
            return {
                "status": "needs_more_info",
                "missing_fields": assessment.missing_fields,
                "next_question": assessment.next_question,
                "answers_so_far": assessment.answers,
                "errors": assessment.errors,
            }
        level = RISK_LEVELS[assessment.level]

    if tickers:
        selection = {"source": "client", "tickers": tickers}
    else:
        s = suggest(data, level, filters=filters, persona=persona)
        selection = {
            "source": "suggested",
            "tickers": s.tickers,
            "picks": s.picks,
            "skipped_slots": s.skipped_slots,
            "candidates_considered": s.candidates_considered,
        }

    horizon = years or (HORIZON_YEARS.get(assessment.answers.get("horizon"), 1) if assessment else 1)
    portfolio = build_portfolio(data, selection["tickers"], level, years=horizon, amount=amount, scenario=scenario)
    return {
        "status": "ok",
        "risk_profile": assessment.to_dict() if assessment else {"level": level.key, "label": level.label},
        "selection": selection,
        "portfolio": portfolio,
        "disclaimer": "Educational prototype, not personal financial advice.",
    }
