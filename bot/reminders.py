import asyncio
import logging
from datetime import UTC, datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import Settings
from bot.models import Application, ApplicationState, utcnow
from bot.services.files import remove_application_files
from bot.services.working_time import format_deadline

logger = logging.getLogger(__name__)


def aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


async def process_reminders(
    session: AsyncSession,
    bot: Bot,
    settings: Settings,
) -> None:
    now = utcnow()
    applications = list(
        await session.scalars(
            select(Application).where(
                Application.state.in_(
                    [
                        ApplicationState.AWAITING_PHOTO.value,
                        ApplicationState.IN_WORK.value,
                        ApplicationState.RESULT_SENT.value,
                        ApplicationState.HANDOFF.value,
                    ]
                )
            )
        )
    )
    for application in applications:
        if (
            application.state == ApplicationState.AWAITING_PHOTO.value
            and application.quiz_completed_at
            and not application.user_reminder_sent
            and now - aware(application.quiz_completed_at) >= timedelta(hours=24)
        ):
            try:
                await bot.send_message(
                    application.user_id,
                    "Вы прошли квиз, но не прислали фото 🌿 Осталось только загрузить "
                    "селфи анфас при дневном свете, и мы подготовим визуализацию.",
                )
                application.user_reminder_sent = 1
            except TelegramAPIError:
                application.user_reminder_sent = 1

        if application.state == ApplicationState.IN_WORK.value and application.deadline_at:
            deadline = aware(application.deadline_at)
            deadline_text = format_deadline(deadline, now, settings.timezone)
            if (
                not application.admin_reminder_sent
                and now >= deadline - timedelta(minutes=30)
                and now < deadline
                and settings.admin_chat_id
            ):
                try:
                    await bot.send_message(
                        settings.admin_chat_id,
                        f"⏳ Заявка #{application.id}: осталось меньше 30 минут. "
                        f"Срок: {deadline_text}.",
                    )
                    application.admin_reminder_sent = 1
                except TelegramAPIError:
                    logger.exception("Не удалось напомнить о заявке %s", application.id)
            if not application.overdue_notice_sent and now >= deadline and settings.admin_chat_id:
                try:
                    await bot.send_message(
                        settings.admin_chat_id,
                        f"🚨 Заявка #{application.id} просрочена ({deadline_text}). "
                        "Нужно обработать фото или написать клиенту о новом сроке.",
                    )
                    application.overdue_notice_sent = 1
                except TelegramAPIError:
                    logger.exception("Не удалось сообщить о просрочке заявки %s", application.id)

        if (
            application.result_sent_at
            and (application.original_path or application.visualization_path)
            and now - aware(application.result_sent_at) >= timedelta(days=settings.retention_days)
        ):
            remove_application_files(application)
    await session.commit()


async def reminder_loop(
    session_factory: async_sessionmaker[AsyncSession],
    bot: Bot,
    settings: Settings,
) -> None:
    while True:
        try:
            async with session_factory() as session:
                await process_reminders(session, bot, settings)
        except Exception:
            logger.exception("Ошибка фоновой обработки напоминаний")
        await asyncio.sleep(60)
