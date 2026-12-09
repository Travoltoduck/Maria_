import pytest

from bot.content import QUESTIONS
from bot.services.quiz import apply_answer, empty_scores, leaders


@pytest.mark.parametrize(
    ("letter", "expected"),
    [("A", "fine"), ("B", "tired"), ("C", "deform"), ("D", "muscular")],
)
def test_each_type_wins_with_consistent_answers(letter: str, expected: str) -> None:
    scores = empty_scores()
    for question_index in range(len(QUESTIONS)):
        scores = apply_answer(scores, question_index, letter)
    assert scores[expected] == len(QUESTIONS)
    assert leaders(scores) == [expected]


def test_tie_returns_all_leaders_in_stable_order() -> None:
    scores = empty_scores()
    scores = apply_answer(scores, 0, "A")
    scores = apply_answer(scores, 1, "B")
    assert leaders(scores) == ["fine", "tired"]


def test_invalid_answer_is_rejected() -> None:
    with pytest.raises(ValueError):
        apply_answer(empty_scores(), 0, "X")
    with pytest.raises(ValueError):
        apply_answer(empty_scores(), 99, "A")
