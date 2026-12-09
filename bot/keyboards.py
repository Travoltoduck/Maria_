from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.content import QUESTIONS, TIE_LABELS


def consent_keyboard(application_id: int, privacy_url: str | None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Согласна 🌿", callback_data=f"consent:{application_id}")
    if privacy_url:
        builder.button(text="Условия обработки данных", url=privacy_url)
    builder.adjust(1)
    return builder.as_markup()


def question_keyboard(application_id: int, question_index: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for option in QUESTIONS[question_index].options:
        builder.button(
            text=f"{option.letter} — {option.text}",
            callback_data=f"q:{application_id}:{question_index}:{option.letter}",
        )
    builder.adjust(1)
    return builder.as_markup()


def tiebreak_keyboard(application_id: int, tied_types: list[str]) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=TIE_LABELS[result_type],
            callback_data=f"tie:{application_id}:{result_type}",
        )
        for result_type in tied_types
    ]
    return InlineKeyboardMarkup(inline_keyboard=[[button] for button in buttons])


def handoff_keyboard(application_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="РАЗБОР 🌿", callback_data=f"handoff:{application_id}")]
        ]
    )


def admin_contact_keyboard(admin_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Написать администратору",
                    url=f"https://t.me/{admin_username}",
                )
            ]
        ]
    )


def delete_confirmation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Да, удалить мои данные", callback_data="delete:yes")],
            [InlineKeyboardButton(text="Отмена", callback_data="delete:no")],
        ]
    )
