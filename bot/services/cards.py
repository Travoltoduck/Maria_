import html

from bot.content import QUESTIONS, TYPE_NAMES
from bot.models import Application


def answer_summaries(application: Application) -> list[str]:
    summaries = []
    for index, letter in enumerate(application.answers):
        if index >= len(QUESTIONS):
            break
        option = next(
            (item for item in QUESTIONS[index].options if item.letter == letter),
            None,
        )
        if option:
            summaries.append(f"{index + 1}. {option.short}")
    return summaries


def admin_card(application: Application, deadline: str | None = None) -> str:
    telegram = f"@{application.username}" if application.username else f"ID {application.user_id}"
    result = TYPE_NAMES.get(application.result_type or "", "ещё не определён")
    lines = [
        f"🆕 Заявка #{application.id}",
        f"Имя: {html.escape(application.full_name)}",
        f"Telegram: {html.escape(telegram)}",
        f"Тип: {result}",
        f"Источник: {application.source}",
    ]
    if deadline:
        lines.append(f"Обработать: {deadline}")
    lines.extend(["", "Ответы:", *answer_summaries(application)])
    lines.extend(["", "👉 Ответьте на это сообщение готовым фото визуализации."])
    return "\n".join(lines)
