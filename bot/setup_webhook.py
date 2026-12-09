import asyncio

from bot.config import get_settings
from bot.runtime import create_bot, prepare_directories, set_bot_commands


async def main() -> None:
    settings = get_settings()
    if not settings.webhook_url or not settings.webhook_secret:
        raise RuntimeError("Укажите WEBHOOK_URL и WEBHOOK_SECRET в .env")

    prepare_directories(settings)
    bot = create_bot(settings)
    try:
        await set_bot_commands(bot)
        await bot.set_webhook(
            url=f"{settings.webhook_url}/telegram/webhook",
            secret_token=settings.webhook_secret,
            drop_pending_updates=False,
        )
        webhook = await bot.get_webhook_info()
        print(f"Webhook установлен: {webhook.url}")
        print(f"Ожидающих обновлений: {webhook.pending_update_count}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
