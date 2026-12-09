import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.content import (
    CERTIFICATE_WELCOME,
    CONSENT_TEXT,
    PHOTO_REQUEST,
    QUESTIONS,
    RESULT_DISCLAIMER,
    RESULTS,
    WELCOME,
)
from bot.keyboards import (
    admin_contact_keyboard,
    consent_keyboard,
    delete_confirmation_keyboard,
    question_keyboard,
    tiebreak_keyboard,
)
from bot.models import Application, ApplicationState, Event, utcnow
from bot.services.applications import (
    add_event,
    create_application,
    get_active_application,
    get_owned_application,
)
from bot.services.cards import admin_card
from bot.services.files import download_file, remove_application_files
from bot.services.quiz import apply_answer, leaders
from bot.services.working_time import calculate_deadline, format_deadline

router = Router(name="user")
logger = logging.getLogger(__name__)
ALLOWED_SOURCES = {"instagram", "vk", "telegram", "certificate", "direct"}


def question_text(question_index: int) -> str:
    return f"Вопрос {question_index + 1} из {len(QUESTIONS)}\n\n{QUESTIONS[question_index].text}"


def parse_callback_id(data: str, prefix: str) -> int | None:
    parts = data.split(":")
    if len(parts) < 2 or parts[0] != prefix or not parts[1].isdigit():
        return None
    return int(parts[1])


@router.message(CommandStart(), F.chat.type == "private")
async def start(message: Message, session: AsyncSession, settings: Settings) -> None:
    user = message.from_user
    if user is None:
        return
    raw_source = (message.text or "").partition(" ")[2].strip().lower()
    source = raw_source if raw_source in ALLOWED_SOURCES else "direct"
    application = await create_application(
        session=session,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        source=source,
    )
    welcome = CERTIFICATE_WELCOME if source == "certificate" else WELCOME
    await message.answer(welcome)
    await message.answer(
        CONSENT_TEXT,
        reply_markup=consent_keyboard(application.id, settings.privacy_url),
    )


@router.callback_query(F.data.startswith("consent:"))
async def accept_consent(callback: CallbackQuery, session: AsyncSession) -> None:
    if callback.from_user is None or callback.message is None:
        return
    application_id = parse_callback_id(callback.data or "", "consent")
    application = (
        await get_owned_application(session, application_id, callback.from_user.id)
        if application_id
        else None
    )
    if application is None:
        await callback.answer("Заявка не найдена. Начните заново: /start", show_alert=True)
        return
    if application.state != ApplicationState.CONSENT.value:
        await callback.answer("Согласие уже учтено")
        return
    application.state = ApplicationState.QUIZ.value
    application.consent_at = utcnow()
    await session.commit()
    await callback.answer("Спасибо!")
    await callback.message.edit_text(
        question_text(0),
        reply_markup=question_keyboard(application.id, 0),
    )


async def finish_quiz(
    message: Message,
    application: Application,
    session: AsyncSession,
    result_type: str,
) -> None:
    application.result_type = result_type
    application.state = ApplicationState.AWAITING_PHOTO.value
    application.quiz_completed_at = utcnow()
    application.tied_types = []
    await add_event(session, application, "quiz_completed")
    await session.commit()
    result = RESULTS[result_type]
    await message.edit_text(f"{result.description}\n\n{RESULT_DISCLAIMER}")
    await message.answer(PHOTO_REQUEST)


@router.callback_query(F.data.startswith("q:"))
async def answer_question(callback: CallbackQuery, session: AsyncSession) -> None:
    if callback.message is None:
        return
    parts = (callback.data or "").split(":")
    if len(parts) != 4 or not parts[1].isdigit() or not parts[2].isdigit():
        await callback.answer("Некорректный ответ", show_alert=True)
        return
    application_id, question_index = int(parts[1]), int(parts[2])
    letter = parts[3]
    application = await get_owned_application(session, application_id, callback.from_user.id)
    if application is None:
        await callback.answer("Заявка не найдена. Начните заново: /start", show_alert=True)
        return
    if application.state != ApplicationState.QUIZ.value or question_index != len(
        application.answers
    ):
        await callback.answer("Этот ответ уже учтён")
        return
    try:
        application.scores = apply_answer(application.scores, question_index, letter)
    except ValueError:
        await callback.answer("Неизвестный ответ", show_alert=True)
        return
    application.answers = [*application.answers, letter]
    next_index = question_index + 1
    await callback.answer()
    if next_index < len(QUESTIONS):
        await session.commit()
        await callback.message.edit_text(
            question_text(next_index),
            reply_markup=question_keyboard(application.id, next_index),
        )
        return
    winners = leaders(application.scores)
    if len(winners) > 1:
        application.state = ApplicationState.TIEBREAK.value
        application.tied_types = winners
        await session.commit()
        await callback.message.edit_text(
            "Остался один уточняющий вопрос:\n\nЧто из этого беспокоит вас сильнее всего?",
            reply_markup=tiebreak_keyboard(application.id, winners),
        )
        return
    await finish_quiz(callback.message, application, session, winners[0])


@router.callback_query(F.data.startswith("tie:"))
async def answer_tiebreak(callback: CallbackQuery, session: AsyncSession) -> None:
    if callback.message is None:
        return
    parts = (callback.data or "").split(":")
    if len(parts) != 3 or not parts[1].isdigit():
        await callback.answer("Некорректный ответ", show_alert=True)
        return
    application = await get_owned_application(session, int(parts[1]), callback.from_user.id)
    result_type = parts[2]
    if (
        application is None
        or application.state != ApplicationState.TIEBREAK.value
        or result_type not in application.tied_types
    ):
        await callback.answer("Этот ответ уже не актуален", show_alert=True)
        return
    await callback.answer()
    await finish_quiz(callback.message, application, session, result_type)


@router.message(F.photo, F.chat.type == "private")
async def receive_photo(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    user = message.from_user
    if user is None or not message.photo:
        return
    application = await get_active_application(session, user.id)
    if application is None or application.state != ApplicationState.AWAITING_PHOTO.value:
        await message.answer("Сначала пройдите квиз. Начните с команды /start")
        return
    now = utcnow()
    deadline = calculate_deadline(
        now,
        timezone=settings.timezone,
        work_start_hour=settings.work_start_hour,
        work_end_hour=settings.work_end_hour,
        response_hours=settings.response_hours,
    )
    file_id = message.photo[-1].file_id
    path = await download_file(bot, file_id, settings.storage_dir, application.id, "original")
    application.original_file_id = file_id
    application.original_path = str(path)
    application.photo_received_at = now
    application.deadline_at = deadline
    application.state = ApplicationState.IN_WORK.value
    await add_event(session, application, "photo_received")
    await session.commit()

    deadline_text = format_deadline(deadline, now, settings.timezone)
    await message.answer(
        "Фото получили, спасибо 🌿\n\n"
        "Администратор вручную подготовит вашу визуализацию с учётом типа старения. "
        f"Ориентировочно пришлём {deadline_text}."
    )
    if not settings.admin_chat_id:
        logger.warning(
            "ADMIN_CHAT_ID не настроен: заявка %s сохранена без отправки в группу", application.id
        )
        return
    try:
        sent = await bot.send_photo(
            chat_id=settings.admin_chat_id,
            photo=file_id,
            caption=admin_card(application, deadline_text),
        )
    except TelegramAPIError:
        logger.exception(
            "Не удалось отправить заявку %s в администраторскую группу", application.id
        )
        return
    application.admin_chat_id = sent.chat.id
    application.admin_message_id = sent.message_id
    await session.commit()


async def perform_handoff(
    application: Application,
    session: AsyncSession,
    bot: Bot,
    settings: Settings,
) -> None:
    if application.state != ApplicationState.HANDOFF.value:
        application.state = ApplicationState.HANDOFF.value
        application.handoff_at = utcnow()
        await add_event(session, application, "handoff")
        await session.commit()
        if settings.admin_chat_id:
            telegram = (
                f"@{application.username}" if application.username else f"ID {application.user_id}"
            )
            try:
                await bot.send_message(
                    settings.admin_chat_id,
                    f"🔔 РАЗБОР по заявке #{application.id}\n"
                    f"{html.escape(application.full_name)} — {html.escape(telegram)}\n"
                    "Человек хочет записаться на диагностику. Свяжитесь с ним.",
                )
            except TelegramAPIError:
                logger.exception("Не удалось передать РАЗБОР по заявке %s", application.id)


@router.callback_query(F.data.startswith("handoff:"))
async def handoff_callback(
    callback: CallbackQuery,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    application_id = parse_callback_id(callback.data or "", "handoff")
    application = (
        await get_owned_application(session, application_id, callback.from_user.id)
        if application_id
        else None
    )
    if application is None:
        await callback.answer("Заявка не найдена. Начните заново: /start", show_alert=True)
        return
    await perform_handoff(application, session, bot, settings)
    await callback.answer("Передаю администратору")
    if callback.message is not None:
        await callback.message.answer(
            "Спасибо! Администратор получил уведомление и поможет с записью на диагностику. "
            "Вы можете написать ему прямо сейчас:",
            reply_markup=admin_contact_keyboard(settings.admin_username),
        )


@router.message(
    F.chat.type == "private", F.text.func(lambda text: text.strip().upper() == "РАЗБОР")
)
async def handoff_text(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    if message.from_user is None:
        return
    application = await get_active_application(session, message.from_user.id)
    if application is None:
        await message.answer("Сначала пройдите квиз: /start")
        return
    await perform_handoff(application, session, bot, settings)
    await message.answer(
        "Спасибо! Администратор получил уведомление и поможет с записью на диагностику:",
        reply_markup=admin_contact_keyboard(settings.admin_username),
    )


@router.message(Command("delete"), F.chat.type == "private")
async def request_deletion(message: Message) -> None:
    await message.answer(
        "Удалить ваши заявки, ответы и сохранённые фотографии? Это действие нельзя отменить.",
        reply_markup=delete_confirmation_keyboard(),
    )


@router.callback_query(F.data == "delete:no")
async def cancel_deletion(callback: CallbackQuery) -> None:
    await callback.answer("Удаление отменено")
    if callback.message is not None:
        await callback.message.edit_text("Данные не удалены.")


@router.callback_query(F.data == "delete:yes")
async def confirm_deletion(
    callback: CallbackQuery,
    bot: Bot,
    session: AsyncSession,
) -> None:
    user_id = callback.from_user.id
    applications = list(
        await session.scalars(select(Application).where(Application.user_id == user_id))
    )
    admin_messages = [
        (item.admin_chat_id, item.admin_message_id)
        for item in applications
        if item.admin_chat_id and item.admin_message_id
    ]
    for application in applications:
        remove_application_files(application)
    await session.execute(delete(Event).where(Event.user_id == user_id))
    await session.execute(delete(Application).where(Application.user_id == user_id))
    await session.commit()
    for chat_id, message_id in admin_messages:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=message_id)
        except TelegramAPIError:
            logger.info("Telegram не позволил удалить сообщение %s заявки", message_id)
    await callback.answer("Данные удалены")
    if callback.message is not None:
        await callback.message.edit_text(
            "Ваши заявки и сохранённые файлы удалены. Если вы уже получили изображения "
            "в Telegram, их копии в переписке можно удалить отдельно."
        )


@router.message(F.chat.type == "private")
async def private_fallback(message: Message, session: AsyncSession) -> None:
    if message.from_user is None or (message.text or "").startswith("/"):
        return
    application = await get_active_application(session, message.from_user.id)
    if application is None:
        await message.answer("Начните с команды /start")
    elif application.state == ApplicationState.AWAITING_PHOTO.value:
        await message.answer("Пришлите, пожалуйста, фотографию анфас одним сообщением.")
    elif application.state in (ApplicationState.QUIZ.value, ApplicationState.TIEBREAK.value):
        await message.answer("Выберите ответ с помощью кнопок под последним вопросом.")
    elif application.state == ApplicationState.CONSENT.value:
        await message.answer("Для продолжения подтвердите согласие кнопкой под сообщением.")
    else:
        await message.answer(
            "Для связи с администратором напишите РАЗБОР или начните новый тест: /start"
        )
