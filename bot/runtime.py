import os
from copy import copy
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, Update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import Settings
from bot.db import create_engine, create_session_factory, init_db
from bot.handlers.admin import router as admin_router
from bot.handlers.user import router as user_router
from bot.middleware import DatabaseMiddleware
from bot.reminders import process_reminders


def create_bot(settings: Settings) -> Bot:
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    session = AiohttpSession(proxy=proxy) if proxy else None
    return Bot(
        token=settings.bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher["settings"] = settings
    dispatcher.update.middleware(DatabaseMiddleware(session_factory))
    dispatcher.include_router(copy(admin_router))
    dispatcher.include_router(copy(user_router))
    return dispatcher


async def set_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Начать тест"),
            BotCommand(command="delete", description="Удалить мои данные"),
        ]
    )


def prepare_directories(settings: Settings) -> None:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.before_after_dir.mkdir(parents=True, exist_ok=True)


async def process_webhook_update(payload: dict[str, Any], settings: Settings) -> None:
    prepare_directories(settings)
    engine = create_engine(settings.database_url)
    bot = create_bot(settings)
    try:
        await init_db(engine)
        session_factory = create_session_factory(engine)
        dispatcher = create_dispatcher(settings, session_factory)
        update = Update.model_validate(payload)
        await dispatcher.feed_update(bot, update)
    finally:
        await bot.session.close()
        await engine.dispose()


async def process_reminders_once(settings: Settings) -> None:
    prepare_directories(settings)
    engine = create_engine(settings.database_url)
    bot = create_bot(settings)
    try:
        await init_db(engine)
        session_factory = create_session_factory(engine)
        async with session_factory() as session:
            await process_reminders(session, bot, settings)
    finally:
        await bot.session.close()
        await engine.dispose()
