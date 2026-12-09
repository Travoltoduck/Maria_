import asyncio
import logging

from bot.config import get_settings
from bot.db import create_engine, create_session_factory, init_db
from bot.reminders import reminder_loop
from bot.runtime import (
    create_bot,
    create_dispatcher,
    prepare_directories,
    set_bot_commands,
)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    settings = get_settings()
    prepare_directories(settings)

    engine = create_engine(settings.database_url)
    await init_db(engine)
    session_factory = create_session_factory(engine)
    bot = create_bot(settings)
    dispatcher = create_dispatcher(settings, session_factory)

    await set_bot_commands(bot)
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
