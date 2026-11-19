"""Risk levels and client personas.

**Risk levels** are the assignment's "low / mid / high risk aversion" parameter. Each one sets:

* ``risk_aversion`` (lambda in the mean-variance utility ``w'mu - lambda/2 * w'Sigma*w``),
  calibrated with ``scripts/calibrate.py`` so a diversified basket lands near the target equity share;
* guard-rails (equity range, minimum bonds + cash, caps) that always hold.

**Personas** are shortcuts for common clients. They pre-fill questionnaire answers and filters, and
can add building blocks. The client can still override anything.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class RiskLevel:
    key: str  # 'high' | 'mid' | 'low'  (risk AVERSION)
    label: str  # client-facing name
    description: str
    risk_aversion: float  # lambda
    target_equity: float  # what lambda is calibrated to
    equity_min: float
    equity_max: float
    min_defensive: float  # minimum share in bonds + cash
    max_weight: float  # maximum in any one fund
    max_sector_theme: float  # maximum in sector / theme funds combined
    max_commodity: float
    max_real_estate: float
    max_cash: float  # cash cap, so bonds (not cash) form the cushion
    slots: tuple[str, ...]  # building blocks used when suggesting funds

    def to_dict(self) -> dict:
        return asdict(self)


# Lambda values come from scripts/calibrate.py (re-run it if the data or CAPM settings change).
RISK_LEVELS: dict[str, RiskLevel] = {
    "high": RiskLevel(
        key="high",
        label="Cautious",
        description="Stability first. Mostly bonds and cash, with a smaller share in stocks.",
        risk_aversion=11.2,
        target_equity=0.30,
        equity_min=0.20,
        equity_max=0.40,
        min_defensive=0.55,
        max_weight=0.40,
        max_sector_theme=0.0,
        max_commodity=0.05,
        max_real_estate=0.05,
        max_cash=0.25,
        slots=("ca_equity", "us_equity", "intl_equity", "ca_bonds", "global_bonds", "inflation_bonds", "cash"),
    ),
    "mid": RiskLevel(
        key="mid",
        label="Balanced",
        description="Growth with a meaningful cushion of bonds.",
        risk_aversion=6.1,
        target_equity=0.60,
        equity_min=0.50,
        equity_max=0.70,
        min_defensive=0.25,
        max_weight=0.35,
        max_sector_theme=0.10,
        max_commodity=0.10,
        max_real_estate=0.10,
        max_cash=0.10,
        slots=("ca_equity", "us_equity", "intl_equity", "em_equity", "ca_bonds", "global_bonds", "cash"),
    ),
    "low": RiskLevel(
        key="low",
        label="Adventurous",
        description="Long-term growth, comfortable with large swings.",
        risk_aversion=4.1,
        target_equity=0.90,
        equity_min=0.80,
        equity_max=0.97,
        min_defensive=0.03,
        max_weight=0.35,
        max_sector_theme=0.20,
        max_commodity=0.10,
        max_real_estate=0.15,
        max_cash=0.05,
        slots=("ca_equity", "us_equity", "intl_equity", "em_equity", "ca_bonds"),
    ),
}

# Words people (and the chat AI) may use for each level.
LEVEL_ALIASES = {
    "cautious": "high",
    "conservative": "high",
    "high": "high",
    "balanced": "mid",
    "moderate": "mid",
    "medium": "mid",
    "mid": "mid",
    "adventurous": "low",
    "growth": "low",
    "aggressive": "low",
    "low": "low",
}
LEVEL_ORDER = ["low", "mid", "high"]  # least to most cautious


def resolve_level(value: str) -> RiskLevel:
    key = LEVEL_ALIASES.get(str(value).strip().lower())
    if key is None:
        raise ValueError(
            f"Unknown risk level '{value}'. Use one of: cautious, balanced, adventurous (or high/mid/low)."
        )
    return RISK_LEVELS[key]


def more_cautious(key: str) -> str:
    """The next level towards caution (high stays high)."""
    i = LEVEL_ORDER.index(key)
    return LEVEL_ORDER[min(i + 1, len(LEVEL_ORDER) - 1)]


def most_cautious(*keys: str) -> str:
    return max(keys, key=LEVEL_ORDER.index)


@dataclass(frozen=True)
class Persona:
    key: str
    label: str
    description: str
    # Pre-filled questionnaire answers (question id -> answer value). The chat confirms them.
    prefill: dict = field(default_factory=dict)
    # Filters applied on top of the client's own.
    filters: dict = field(default_factory=dict)
    # Extra building blocks added to the risk level's slots.
    extra_slots: tuple[str, ...] = ()
    # Questions that must always be asked even if pre-filled (feelings can't be assumed from age).
    always_ask: tuple[str, ...] = ("drop_reaction", "range_choice")

    def to_dict(self) -> dict:
        return asdict(self)


PERSONAS: dict[str, Persona] = {
    "pensioner": Persona(
        key="pensioner",
        label="Pensioner / retiree",
        description="Retired, drawing income from savings, protecting what they have.",
        prefill={"horizon": "3to7", "withdrawals": "some", "income": "none", "goal": "income"},
        filters={"exclude_sector_theme": True},
        extra_slots=("income_equity",),
    ),
    "pre_retiree": Persona(
        key="pre_retiree",
        label="Pre-retiree (55 to 65)",
        description="Retiring within about 10 years, starting to protect savings.",
        prefill={"horizon": "7to15", "withdrawals": "none", "income": "steady", "goal": "balanced"},
        extra_slots=("inflation_bonds",),
    ),
    "mid_career": Persona(
        key="mid_career",
        label="Mid-career saver",
        description="Saving steadily for retirement, decades away.",
        prefill={"horizon": "gt15", "withdrawals": "none", "income": "steady"},
    ),
    "young_professional": Persona(
        key="young_professional",
        label="Young professional",
        description="Long horizon, building wealth, comfortable learning as they go.",
        prefill={"horizon": "gt15", "withdrawals": "none", "income": "steady", "goal": "growth"},
    ),
    "home_saver": Persona(
        key="home_saver",
        label="Home deposit saver",
        description="Saving for a home deposit in the next few years.",
        prefill={"horizon": "lt3", "withdrawals": "none", "goal": "preserve"},
        filters={"exclude_sector_theme": True},
        extra_slots=("short_bonds",),
    ),
    "values_investor": Persona(
        key="values_investor",
        label="Values-based investor",
        description="Wants investments screened for environmental, social and governance criteria.",
        filters={"esg_preferred": True},
    ),
}


def get_persona(key: str | None) -> Persona | None:
    if key in (None, ""):
        return None
    if key not in PERSONAS:
        raise ValueError(f"Unknown persona '{key}'. Use one of: {', '.join(PERSONAS)}.")
    return PERSONAS[key]
