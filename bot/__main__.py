import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from bot.config import get_settings
from bot.db import create_engine, create_session_factory, init_db
from bot.handlers.admin import router as admin_router
from bot.handlers.user import router as user_router
from bot.middleware import DatabaseMiddleware
from bot.reminders import reminder_loop


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    settings = get_settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.before_after_dir.mkdir(parents=True, exist_ok=True)

    engine = create_engine(settings.database_url)
    await init_db(engine)
    session_factory = create_session_factory(engine)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher["settings"] = settings
    dispatcher.update.middleware(DatabaseMiddleware(session_factory))
    dispatcher.include_router(admin_router)
    dispatcher.include_router(user_router)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Начать тест"),
            BotCommand(command="delete", description="Удалить мои данные"),
        ]
    )
    await bot.delete_webhook(drop_pending_updates=False)
    background_task = asyncio.create_task(reminder_loop(session_factory, bot, settings))
    try:
        await dispatcher.start_polling(bot, settings=settings)
    finally:
        background_task.cancel()
        await asyncio.gather(background_task, return_exceptions=True)
        await bot.session.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
