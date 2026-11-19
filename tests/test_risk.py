"""Questionnaire scoring, overrides and partial answers."""

from app.core.risk import QUESTIONS, assess
from tests.conftest import COMPLETE_ANSWERS


def test_partial_answers_ask_next_question():
    a = assess({"horizon": "gt15"})
    assert not a.complete
    assert a.next_question["id"] == "withdrawals"
    assert len(a.missing_fields) == len(QUESTIONS) - 1


def test_balanced_answers():
    a = assess(COMPLETE_ANSWERS)
    assert a.complete and a.level == "mid"
    assert "balanced" in a.confirmation_text


def test_lowest_of_capacity_and_willingness_wins():
    bold = {
        **COMPLETE_ANSWERS,
        "horizon": "gt15",
        "drop_reaction": "buy_more",
        "range_choice": "d",
        "goal": "growth",
        "experience": "a_lot",
        "income": "none",
        "emergency_fund": "lt3m",
    }
    a = assess(bold)
    assert a.willingness_level == "low" and a.capacity_level == "mid"
    assert a.level == "mid"


def test_short_horizon_forces_cautious():
    a = assess({**COMPLETE_ANSWERS, "horizon": "lt3", "drop_reaction": "buy_more", "goal": "growth"})
    assert a.level == "high" and a.overrides


def test_sell_all_caps_at_balanced():
    a = assess(
        {
            **COMPLETE_ANSWERS,
            "horizon": "gt15",
            "drop_reaction": "sell_all",
            "range_choice": "d",
            "goal": "growth",
            "experience": "a_lot",
        }
    )
    assert a.level in ("mid", "high")
    assert a.contradictions


def test_client_can_only_move_more_cautious():
    a = assess(COMPLETE_ANSWERS, client_adjustment="more_cautious")
    assert a.level == "high"
    b = assess(COMPLETE_ANSWERS, client_adjustment="more_adventurous")
    assert b.level == "mid" and b.errors


def test_invalid_answer_is_reported():
    a = assess({"horizon": "next week"})
    assert a.errors and "horizon" in a.missing_fields


def test_persona_prefills_but_still_asks_feelings():
    a = assess({}, persona="pensioner")
    assert "horizon" not in a.missing_fields
    assert "drop_reaction" in a.missing_fields and "range_choice" in a.missing_fields
