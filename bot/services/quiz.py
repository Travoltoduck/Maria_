from bot.content import QUESTIONS

RESULT_TYPES = ("fine", "tired", "deform", "muscular")


def empty_scores() -> dict[str, int]:
    return {result_type: 0 for result_type in RESULT_TYPES}


def apply_answer(scores: dict[str, int], question_index: int, letter: str) -> dict[str, int]:
    if not 0 <= question_index < len(QUESTIONS):
        raise ValueError("Неизвестный вопрос")
    options = {option.letter: option for option in QUESTIONS[question_index].options}
    if letter not in options:
        raise ValueError("Неизвестный ответ")
    updated = dict(scores)
    result_type = options[letter].result_type
    updated[result_type] = updated.get(result_type, 0) + 1
    return updated


def leaders(scores: dict[str, int]) -> list[str]:
    if not scores:
        raise ValueError("Баллы не рассчитаны")
    highest = max(scores.values())
    return [result_type for result_type in RESULT_TYPES if scores.get(result_type) == highest]
