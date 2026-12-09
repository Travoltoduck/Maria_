import asyncio

from aiogram.types import WebhookInfo

from bot.config import Settings, get_settings
from bot.runtime import create_bot, prepare_directories, set_bot_commands


async def configure_webhook(settings: Settings) -> WebhookInfo:
    if not settings.webhook_url or not settings.webhook_secret:
        raise RuntimeError("Укажите WEBHOOK_URL и WEBHOOK_SECRET в настройках")

    prepare_directories(settings)
    bot = create_bot(settings)
    try:
        await set_bot_commands(bot)
        await bot.set_webhook(
            url=f"{settings.webhook_url}/telegram/webhook",
            secret_token=settings.webhook_secret,
            drop_pending_updates=False,
        )
        return await bot.get_webhook_info()
    finally:
        await bot.session.close()


async def main() -> None:
    webhook = await configure_webhook(get_settings())
    print(f"Webhook установлен: {webhook.url}")
    print(f"Ожидающих обновлений: {webhook.pending_update_count}")


if __name__ == "__main__":
    asyncio.run(main())
