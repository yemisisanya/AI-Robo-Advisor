"""HTTP endpoints. Each handler is a thin wrapper over app/core so the logic stays testable without HTTP."""

from __future__ import annotations

from typing import Annotated

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from app.api.docs import docs
from app.api.schemas import (
    AdviseRequest,
    BacktestRequest,
    FrontierRequest,
    OptimizeRequest,
    RiskProfileRequest,
    ScenariosRequest,
    SimulateRequest,
    SuggestRequest,
)
from app.config import settings
from app.core.advise import advise
from app.core.backtest import backtest
from app.core.data import get_market_data
from app.core.estimation import SCENARIOS, estimate
from app.core.learn import load_topics, topic_with_examples
from app.core.optimizer import efficient_frontier, optimize
from app.core.portfolio import build_portfolio, compare_scenarios
from app.core.profiles import PERSONAS, RISK_LEVELS, resolve_level
from app.core.risk import QUESTIONS, assess
from app.core.selection import SLOTS, FundFilters, apply_filters, suggest
from app.core.simulate import simulate

router = APIRouter()


def _level(value: str):
    try:
        return resolve_level(value)
    except ValueError as e:
        raise HTTPException(422, detail={"error": "invalid_risk_level", "message": str(e)}) from e


# ---- meta --------------------------------------------------------------------------------------
@router.get("/health", tags=["meta"], summary="Service status", **docs("health"))
def health():
    data = get_market_data()
    return {
        "status": "ok",
        "funds": len(data.funds),
        "eligible_funds": len(data.eligible),
        "data_as_of": data.data_as_of,
    }


@router.get("/assumptions", tags=["meta"], summary="Model assumptions currently in use", **docs("assumptions"))
def assumptions():
    data = get_market_data()
    return {
        "expected_returns": "CAPM: risk-free rate + beta x market premium",
        "market_proxy": settings.market_proxy,
        "risk_free_source": "3-month Government of Canada T-bill yield (Bank of Canada V122531, monthly)",
        "risk_free_basis": settings.risk_free_basis,
        "risk_free_rate": round(data.risk_free_rate(), 4),
        "risk_free_average_over_data": round(float(data.rf_monthly.mean() * 12), 4),
        "scenarios": {
            "long_run": {"label": SCENARIOS["long_run"], "market_premium": settings.market_premium},
            "historical": {
                "label": SCENARIOS["historical"],
                "market_premium": round(float((data.returns[settings.market_proxy] - data.rf_monthly).mean() * 12), 4),
            },
        },
        "default_scenario": settings.default_scenario,
        "history_blend": settings.history_blend,
        "covariance": "Ledoit-Wolf shrinkage on the basket's common window",
        "min_common_months": settings.min_common_months,
        "lookalike_correlation": settings.lookalike_correlation,
        "data_as_of": data.data_as_of,
    }


# ---- profiles and questionnaire -----------------------------------------------------------------
@router.get(
    "/risk-levels", tags=["profiles"], summary="The three risk levels and their guard-rails", **docs("risk_levels")
)
def risk_levels():
    return [lvl.to_dict() for lvl in RISK_LEVELS.values()]


@router.get("/personas", tags=["profiles"], summary="Preset client personas", **docs("personas"))
def personas():
    return [p.to_dict() for p in PERSONAS.values()]


@router.get(
    "/risk-questions", tags=["profiles"], summary="Questionnaire wording and allowed answers", **docs("risk_questions")
)
def risk_questions():
    return [q.to_dict() for q in QUESTIONS]


@router.post(
    "/risk-profile",
    tags=["profiles"],
    summary="Score answers (partial is fine) into a risk level",
    **docs("risk_profile"),
)
def risk_profile(req: RiskProfileRequest):
    return assess(req.answers, persona=req.persona, client_adjustment=req.client_adjustment).to_dict()


# ---- selection tool -----------------------------------------------------------------------------
@router.get("/etfs", tags=["selection"], summary="List and filter the ETF catalogue", **docs("etfs"))
def list_etfs(
    asset_classes: Annotated[list[str] | None, Query(description="e.g. Equity, Fixed Income")] = None,
    regions: Annotated[list[str] | None, Query()] = None,
    exclude_regions: Annotated[list[str] | None, Query()] = None,
    cad_only: bool = False,
    hedged: bool | None = None,
    esg_only: bool = False,
    exclude_sector_theme: bool = False,
    exclude_sectors: Annotated[list[str] | None, Query()] = None,
    max_fee: float | None = Query(None, description="Decimal, e.g. 0.0025 = 0.25%"),
    passive_only: bool = False,
    exclude_crypto: bool = False,
    search: str | None = None,
    include_ineligible: bool = Query(False, description="Also list catalogue-only funds (e.g. leveraged)"),
):
    data = get_market_data()
    f = FundFilters(
        asset_classes=asset_classes,
        regions=regions,
        exclude_regions=exclude_regions,
        cad_only=cad_only,
        hedged=hedged,
        esg_only=esg_only,
        exclude_sector_theme=exclude_sector_theme,
        exclude_sectors=exclude_sectors,
        max_fee=max_fee,
        passive_only=passive_only,
        exclude_crypto=exclude_crypto,
        search=search,
    )
    pool = data.funds if include_ineligible else data.funds[data.funds["eligible"]]
    rows = apply_filters(pool, f)
    return {"count": len(rows), "etfs": [data.fund_record(t) for t in rows.index]}


@router.get("/etfs/{ticker}", tags=["selection"], summary="One fund's details", **docs("etf"))
def get_etf(ticker: str):
    data = get_market_data()
    t = data.resolve(ticker)
    if t is None:
        raise HTTPException(404, detail={"error": "unknown_ticker", "message": f"No fund '{ticker}'."})
    return data.fund_record(t)


@router.get(
    "/building-blocks", tags=["selection"], summary="Building blocks used for suggestions", **docs("building_blocks")
)
def building_blocks():
    return [{"key": s.key, "label": s.label} for s in SLOTS.values()]


@router.post("/suggest", tags=["selection"], summary="Suggest a small diversified basket", **docs("suggest"))
def suggest_basket(req: SuggestRequest):
    data = get_market_data()
    return suggest(data, _level(req.risk_level), filters=req.filters, persona=req.persona).__dict__


# ---- portfolio ----------------------------------------------------------------------------------
@router.post("/optimize", tags=["portfolio"], summary="Optimal weights for a basket", **docs("optimize"))
def optimize_basket(req: OptimizeRequest):
    data = get_market_data()
    min_weights = {data.resolve(k) or k: v for k, v in (req.min_weights or {}).items()}
    return build_portfolio(
        data,
        req.tickers,
        _level(req.risk_level),
        min_weights=min_weights,
        years=req.years,
        amount=req.amount,
        drop_duplicates=req.drop_duplicates,
        scenario=req.scenario,
    )


@router.post("/simulate", tags=["portfolio"], summary="Range of outcomes for given weights", **docs("simulate"))
def simulate_weights(req: SimulateRequest):
    data = get_market_data()
    resolved = {data.resolve(k): v for k, v in req.weights.items()}
    if None in resolved:
        raise HTTPException(422, detail={"error": "unknown_ticker", "message": "One or more tickers are unknown."})
    total = sum(resolved.values())
    if abs(total - 1) > 1e-3:
        raise HTTPException(
            422, detail={"error": "invalid_weights", "message": f"Weights add up to {total:.3f}, not 1."}
        )
    tickers = list(resolved)
    est = estimate(data, tickers, scenario=req.scenario)
    return simulate(est, np.array([resolved[t] for t in tickers]), years=req.years, amount=req.amount)


@router.post("/backtest", tags=["portfolio"], summary="Walk-forward backtest against benchmarks", **docs("backtest"))
def backtest_basket(req: BacktestRequest):
    data = get_market_data()
    level = _level(req.risk_level)
    tickers = (
        [data.resolve(t) or t for t in req.tickers]
        if req.tickers
        else suggest(data, level, filters=req.filters, persona=req.persona).tickers
    )
    return backtest(data, tickers, level, scenario=req.scenario)


@router.post("/frontier", tags=["portfolio"], summary="Efficient frontier points for a chart", **docs("frontier"))
def frontier(req: FrontierRequest):
    data = get_market_data()
    tickers = [data.resolve(t) or t for t in req.tickers]
    est = estimate(data, tickers, scenario=req.scenario)
    level = _level(req.risk_level)
    marks = {}
    for lvl in RISK_LEVELS.values():
        r = optimize(data, est, lvl)
        marks[lvl.label] = {"expected_return": r.expected_return, "volatility": r.volatility}
    return {
        "points": efficient_frontier(est, level.max_weight, req.points),
        "risk_levels": marks,
        "funds": [
            {"ticker": t, "expected_return": float(m), "volatility": float(v)}
            for t, m, v in zip(est.tickers, est.mu, est.vols, strict=True)
        ],
    }


# ---- chat ---------------------------------------------------------------------------------------
@router.post(
    "/advise", tags=["chat"], summary="One call: answers -> risk level -> basket -> portfolio", **docs("advise")
)
def advise_client(req: AdviseRequest):
    return advise(
        get_market_data(),
        answers=req.answers,
        persona=req.persona,
        filters=req.filters,
        tickers=req.tickers,
        client_adjustment=req.client_adjustment,
        risk_level=req.risk_level,
        years=req.years,
        amount=req.amount,
        scenario=req.scenario,
    )


@router.post(
    "/scenarios",
    tags=["portfolio"],
    summary="Compare scenario (a) long-run vs (b) historical premium",
    **docs("scenarios"),
)
def scenarios(req: ScenariosRequest):
    data = get_market_data()
    level = _level(req.risk_level)
    tickers = (
        [data.resolve(t) or t for t in req.tickers]
        if req.tickers
        else suggest(data, level, filters=req.filters, persona=req.persona).tickers
    )
    return compare_scenarios(data, tickers, level, amount=req.amount)


# ---- learn --------------------------------------------------------------------------------------
@router.get("/learn", tags=["learn"], summary="ETF education topics (Task 1)", **docs("learn"))
def learn_topics():
    return [{"id": t.id, "title": t.title, "summary": t.summary} for t in load_topics().values()]


@router.get(
    "/learn/{topic_id}", tags=["learn"], summary="One topic, with live examples from the data", **docs("learn_topic")
)
def learn_topic(topic_id: str):
    topic = topic_with_examples(get_market_data(), topic_id)
    if topic is None:
        raise HTTPException(
            404, detail={"error": "unknown_topic", "message": f"No topic '{topic_id}'.", "topics": list(load_topics())}
        )
    return topic
