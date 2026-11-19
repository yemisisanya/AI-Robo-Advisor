"""Request models. Their field descriptions become the OpenAPI spec, which the chat AI uses as tool
definitions, so keep them short and literal."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.selection import FundFilters

SCENARIO_HELP = "Market premium: 'long_run' (scenario a, 5%) or 'historical' (scenario b, measured in the data)."
RISK_LEVEL_HELP = "Risk level: 'cautious', 'balanced' or 'adventurous' (also accepts high / mid / low risk aversion)."


class RiskProfileRequest(BaseModel):
    answers: dict[str, str] = Field(
        default_factory=dict,
        description="Question id -> answer value (see GET /risk-questions). Partial answers are fine.",
        examples=[
            {
                "horizon": "7to15",
                "withdrawals": "none",
                "emergency_fund": "gte3m",
                "income": "steady",
                "drop_reaction": "hold",
                "range_choice": "b",
                "goal": "balanced",
                "experience": "some",
            }
        ],
    )
    persona: str | None = Field(None, description="Optional persona key from GET /personas; pre-fills likely answers.")
    client_adjustment: str | None = Field(
        None, description="Set to 'more_cautious' if the client wants one level more cautious."
    )


class SuggestRequest(BaseModel):
    risk_level: str = Field(..., description=RISK_LEVEL_HELP, examples=["balanced"])
    persona: str | None = Field(None, description="Optional persona key.")
    filters: FundFilters | None = None


class OptimizeRequest(BaseModel):
    tickers: list[str] = Field(
        ...,
        min_length=2,
        description="Funds to weight. Accepts 'XIC.TO', 'XIC' or 'XIC CN'.",
        examples=[["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"]],
    )
    risk_level: str = Field(..., description=RISK_LEVEL_HELP, examples=["balanced"])
    min_weights: dict[str, float] | None = Field(
        None, description="Funds the client insists on, with a minimum weight (0.05 = 5%)."
    )
    years: int = Field(1, ge=1, le=40, description="Horizon for the outcome range and fan chart.")
    amount: float = Field(10_000, gt=0, description="Amount invested, in CAD.")
    drop_duplicates: bool = Field(True, description="Keep only the cheapest of near-identical funds.")
    scenario: str | None = Field(None, description=SCENARIO_HELP)


class SimulateRequest(BaseModel):
    weights: dict[str, float] = Field(
        ...,
        description="Ticker -> weight; must add up to 1.",
        examples=[{"XIC.TO": 0.25, "XAW.TO": 0.35, "ZAG.TO": 0.40}],
    )
    years: int = Field(10, ge=1, le=40)
    amount: float = Field(10_000, gt=0)
    scenario: str | None = Field(None, description=SCENARIO_HELP)


class BacktestRequest(BaseModel):
    risk_level: str = Field(..., description=RISK_LEVEL_HELP, examples=["balanced"])
    tickers: list[str] | None = Field(None, description="Funds to test. Leave empty to test the suggested basket.")
    persona: str | None = None
    filters: FundFilters | None = None
    scenario: str | None = Field(None, description=SCENARIO_HELP)


class FrontierRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=2, examples=[["XIC.TO", "XAW.TO", "ZAG.TO", "CASH.TO"]])
    risk_level: str = Field("balanced", description=RISK_LEVEL_HELP)
    points: int = Field(25, ge=5, le=100)
    scenario: str | None = Field(None, description=SCENARIO_HELP)


class AdviseRequest(BaseModel):
    answers: dict[str, str] = Field(
        default_factory=dict, description="Questionnaire answers so far (see GET /risk-questions)."
    )
    persona: str | None = Field(None, description="Optional persona key from GET /personas.")
    filters: FundFilters | None = Field(None, description="Client preferences that narrow the funds.")
    tickers: list[str] | None = Field(
        None, description="Funds the client chose. Leave empty to get a suggested basket."
    )
    client_adjustment: str | None = Field(None, description="'more_cautious' to move one level more cautious.")
    risk_level: str | None = Field(None, description="Skip the questionnaire and use this level. " + RISK_LEVEL_HELP)
    years: int | None = Field(None, ge=1, le=40, description="Horizon for outcomes; defaults from the horizon answer.")
    amount: float = Field(10_000, gt=0, description="Amount invested, in CAD.")
    scenario: str | None = Field(None, description=SCENARIO_HELP)


class ScenariosRequest(BaseModel):
    tickers: list[str] | None = Field(None, description="Funds to compare. Leave empty to use the suggested basket.")
    risk_level: str = Field("balanced", description=RISK_LEVEL_HELP)
    persona: str | None = None
    filters: FundFilters | None = None
    amount: float = Field(10_000, gt=0)
