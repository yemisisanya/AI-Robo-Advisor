"""Risk questionnaire: turns a client's answers into a risk level.

Two things are measured separately, the way advisers do suitability ("know your client"):

* **Capacity**: can the client afford losses? (horizon, withdrawals, emergency savings, income)
* **Willingness**: how does the client feel about losses? (reaction to a fall, preferred range,
  goal, experience)

The final level is the more cautious of the two, then hard overrides apply. The client may move
one step *more* cautious, never more adventurous than their capacity allows.

Answers can arrive in any order and in part. ``assess`` reports what is missing and which
question to ask next, so the chat bot never has to track the logic itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.profiles import RISK_LEVELS, get_persona, more_cautious, most_cautious


@dataclass(frozen=True)
class Option:
    value: str
    label: str
    points: int


@dataclass(frozen=True)
class Question:
    id: str
    group: str  # 'capacity' | 'willingness'
    text: str
    options: tuple[Option, ...]
    why: str  # shown to the client if they ask why we need this

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group": self.group,
            "text": self.text,
            "why": self.why,
            "options": [{"value": o.value, "label": o.label} for o in self.options],
        }


QUESTIONS: tuple[Question, ...] = (
    Question(
        "horizon",
        "capacity",
        "When do you expect to need most of this money?",
        (
            Option("lt3", "In less than 3 years", 0),
            Option("3to7", "In 3 to 7 years", 1),
            Option("7to15", "In 7 to 15 years", 2),
            Option("gt15", "In more than 15 years", 3),
        ),
        "Money needed soon has little time to recover from a fall.",
    ),
    Question(
        "withdrawals",
        "capacity",
        "Will you need to take money out regularly, for example to cover living costs?",
        (Option("most", "Yes, most of it", 0), Option("some", "Yes, some of it", 1), Option("none", "No", 2)),
        "Regular withdrawals mean selling, sometimes at a bad moment.",
    ),
    Question(
        "emergency_fund",
        "capacity",
        "Do you have savings set aside for emergencies, separate from this money?",
        (
            Option("no", "No", 0),
            Option("lt3m", "Yes, less than 3 months of expenses", 1),
            Option("gte3m", "Yes, 3 months or more", 2),
        ),
        "Without a cushion, an emergency could force you to sell investments.",
    ),
    Question(
        "income",
        "capacity",
        "How steady is your income?",
        (
            Option("none", "No regular income, or retired", 0),
            Option("variable", "It varies", 1),
            Option("steady", "Steady", 2),
        ),
        "Steady income makes it easier to ride out a bad year.",
    ),
    Question(
        "drop_reaction",
        "willingness",
        "If your investments fell 20% in a few months, what would you most likely do?",
        (
            Option("sell_all", "Sell everything", 0),
            Option("sell_some", "Sell some", 1),
            Option("hold", "Wait for it to recover", 2),
            Option("buy_more", "Invest more", 3),
        ),
        "How people react to a fall matters more than how they say they feel about risk.",
    ),
    Question(
        "range_choice",
        "willingness",
        "Which one-year range for $10,000 would you be most comfortable with?",
        (
            Option("a", "Between $9,700 and $11,200", 0),
            Option("b", "Between $9,200 and $12,100", 1),
            Option("c", "Between $8,900 and $12,600", 2),
            Option("d", "Between $8,500 and $13,500", 3),
        ),
        "Wider ranges mean higher expected growth but deeper possible falls.",
    ),
    Question(
        "goal",
        "willingness",
        "What matters most for this money?",
        (
            Option("preserve", "Keeping it safe", 0),
            Option("income", "Steady income", 1),
            Option("balanced", "A balance of growth and safety", 2),
            Option("growth", "Growing it", 3),
        ),
        "Your goal shapes how much growth to aim for.",
    ),
    Question(
        "experience",
        "willingness",
        "How much investing experience do you have?",
        (Option("none", "None", 0), Option("some", "Some", 1), Option("a_lot", "A lot", 2)),
        "Experience helps people stay calm during market swings.",
    ),
)
QUESTION_BY_ID = {q.id: q for q in QUESTIONS}
CAPACITY_MAX = sum(max(o.points for o in q.options) for q in QUESTIONS if q.group == "capacity")  # 9
WILLINGNESS_MAX = sum(max(o.points for o in q.options) for q in QUESTIONS if q.group == "willingness")  # 11


def _level_from_score(score: int, maximum: int) -> str:
    """Map a score onto low / mid / high risk aversion using thirds of the range."""
    share = score / maximum
    if share < 0.40:
        return "high"
    if share < 0.75:
        return "mid"
    return "low"


@dataclass
class Assessment:
    complete: bool
    answers: dict
    missing_fields: list[str]
    next_question: dict | None
    level: str | None = None
    label: str | None = None
    capacity_score: int | None = None
    willingness_score: int | None = None
    capacity_level: str | None = None
    willingness_level: str | None = None
    overrides: list[str] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)
    confirmation_text: str | None = None
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__.copy()


def _validate(answers: dict) -> tuple[dict, list[str]]:
    clean, errors = {}, []
    for qid, value in answers.items():
        if value in (None, ""):
            continue
        q = QUESTION_BY_ID.get(qid)
        if q is None:
            errors.append(f"Unknown question '{qid}'.")
            continue
        allowed = {o.value for o in q.options}
        if value not in allowed:
            errors.append(f"'{value}' is not a valid answer to '{qid}'. Allowed: {sorted(allowed)}.")
            continue
        clean[qid] = value
    return clean, errors


def _points(qid: str, value: str) -> int:
    return next(o.points for o in QUESTION_BY_ID[qid].options if o.value == value)


def assess(answers: dict | None = None, persona: str | None = None, client_adjustment: str | None = None) -> Assessment:
    """Score the questionnaire.

    ``answers``: question id -> answer value (any subset).
    ``persona``: pre-fills likely answers (the client's own answers win).
    ``client_adjustment``: ``'more_cautious'`` moves one level towards caution after scoring.
    """
    merged = {}
    p = get_persona(persona)
    if p:
        merged.update({k: v for k, v in p.prefill.items() if k not in p.always_ask})
    merged.update(answers or {})
    clean, errors = _validate(merged)

    missing = [q.id for q in QUESTIONS if q.id not in clean]
    if missing:
        return Assessment(
            complete=False,
            answers=clean,
            missing_fields=missing,
            next_question=QUESTION_BY_ID[missing[0]].to_dict(),
            errors=errors,
        )

    capacity = sum(_points(q.id, clean[q.id]) for q in QUESTIONS if q.group == "capacity")
    willingness = sum(_points(q.id, clean[q.id]) for q in QUESTIONS if q.group == "willingness")
    cap_level = _level_from_score(capacity, CAPACITY_MAX)
    will_level = _level_from_score(willingness, WILLINGNESS_MAX)
    level = most_cautious(cap_level, will_level)

    overrides = []
    if clean["horizon"] == "lt3":
        level = "high"
        overrides.append("Money needed within 3 years: cautious profile.")
    if clean["withdrawals"] == "most" and level == "low":
        level = "mid"
        overrides.append("Withdrawing most of the money: no higher than balanced.")
    if clean["emergency_fund"] == "no" and level == "low":
        level = "mid"
        overrides.append("No emergency savings: no higher than balanced.")
    if clean["drop_reaction"] == "sell_all" and level == "low":
        level = "mid"
        overrides.append("Would sell everything after a 20% fall: no higher than balanced.")

    contradictions = []
    if clean["goal"] == "growth" and clean["drop_reaction"] in ("sell_all", "sell_some"):
        contradictions.append(
            "You'd like growth, but a big fall would be hard to sit through. Which matters more to you?"
        )
    if clean["horizon"] in ("7to15", "gt15") and clean["withdrawals"] == "most":
        contradictions.append("You have a long horizon but expect to withdraw most of the money. How much, and when?")
    if LEVEL_RANK[will_level] < LEVEL_RANK[cap_level]:
        contradictions.append(
            "You're comfortable with more risk than your situation allows, so we've used the more cautious level."
        )

    if client_adjustment == "more_cautious":
        level = more_cautious(level)
        overrides.append("Client chose one level more cautious.")
    elif client_adjustment not in (None, ""):
        errors.append("client_adjustment can only be 'more_cautious'.")

    risk = RISK_LEVELS[level]
    return Assessment(
        complete=True,
        answers=clean,
        missing_fields=[],
        next_question=None,
        level=level,
        label=risk.label,
        capacity_score=capacity,
        willingness_score=willingness,
        capacity_level=cap_level,
        willingness_level=will_level,
        overrides=overrides,
        contradictions=contradictions,
        confirmation_text=_confirmation(risk.label),
        errors=errors,
    )


LEVEL_RANK = {"low": 0, "mid": 1, "high": 2}  # higher = more cautious

# One-year outcomes for $10,000 per level from scripts/calibrate.py: (25th, 75th, 5th, 95th percentile).
# The range_choice options above are the 5th to 95th percentile ranges. Re-run the script and paste
# new values whenever the data, CAPM settings or risk levels change.
TYPICAL_RANGES = {
    "Cautious": ("$10,115", "$10,758", "$9,666", "$11,220"),
    "Balanced": ("$10,005", "$11,193", "$9,200", "$12,108"),
    "Adventurous": ("$9,936", "$11,421", "$8,947", "$12,610"),
}


def _confirmation(label: str) -> str:
    p25, p75, p5, _ = TYPICAL_RANGES[label]
    return (
        f"Your answers suggest a {label.lower()} approach. For $10,000, a typical year might end between "
        f"about {p25} and {p75}. In a bad year (1 in 20) it could fall to around {p5}. Does that feel right? "
        "You can choose to be more cautious if you prefer."
    )
