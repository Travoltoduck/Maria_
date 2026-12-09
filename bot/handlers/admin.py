import logging
from io import BytesIO
from pathlib import Path

import qrcode
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, FSInputFile, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.content import BEFORE_AFTER_FILES, FINAL_DISCLAIMER, RESULTS
from bot.keyboards import handoff_keyboard
from bot.models import Application, ApplicationState, utcnow
from bot.services.applications import add_event, get_statistics
from bot.services.files import download_file

router = Router(name="admin")
logger = logging.getLogger(__name__)
EVENT_LABELS = {
    "start": "Переходы",
    "quiz_completed": "Квиз пройден",
    "photo_received": "Фото получено",
    "result_sent": "Результат отправлен",
    "handoff": "РАЗБОР",
}


@router.message(Command("id"))
async def chat_id(message: Message) -> None:
    await message.answer(f"chat_id: `{message.chat.id}`", parse_mode="Markdown")


@router.message(Command("stats"), F.chat.type.in_({"group", "supergroup"}))
async def statistics(message: Message, session: AsyncSession, settings: Settings) -> None:
    if not settings.admin_chat_id:
        await message.answer("Сначала настройте ADMIN_CHAT_ID по команде /id.")
        return
    if message.chat.id != settings.admin_chat_id:
        return
    stats = await get_statistics(session)
    if not stats:
        await message.answer("Заявок пока нет.")
        return
    lines = ["📊 Статистика по источникам", ""]
    for source, events in stats.items():
        lines.append(f"Источник: {source}")
        for event_type, label in EVENT_LABELS.items():
            lines.append(f"• {label}: {events.get(event_type, 0)}")
        lines.append("")
    await message.answer("\n".join(lines))


async def source_links(bot: Bot) -> dict[str, str]:
    me = await bot.get_me()
    return {
        source: f"https://t.me/{me.username}?start={source}"
        for source in ("instagram", "vk", "telegram", "certificate")
    }


@router.message(Command("links"), F.chat.type.in_({"group", "supergroup"}))
async def links(message: Message, bot: Bot, settings: Settings) -> None:
    if not settings.admin_chat_id:
        await message.answer("Сначала настройте ADMIN_CHAT_ID по команде /id.")
        return
    if message.chat.id != settings.admin_chat_id:
        return
    links_by_source = await source_links(bot)
    lines = ["🔗 Ссылки для публикации", ""]
    lines.extend(f"{source}: {url}" for source, url in links_by_source.items())
    await message.answer("\n".join(lines))


@router.message(Command("qr"), F.chat.type.in_({"group", "supergroup"}))
async def certificate_qr(message: Message, bot: Bot, settings: Settings) -> None:
    if not settings.admin_chat_id:
        await message.answer("Сначала настройте ADMIN_CHAT_ID по команде /id.")
        return
    if message.chat.id != settings.admin_chat_id:
        return
    url = (await source_links(bot))["certificate"]
    image = qrcode.make(url)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    await message.answer_photo(
        BufferedInputFile(buffer.getvalue(), filename="certificate_qr.png"),
        caption=f"QR для подарочных сертификатов\n{url}",
    )


async def find_application_by_card(
    session: AsyncSession,
    message: Message,
) -> Application | None:
    if message.reply_to_message is None:
        return None
    return await session.scalar(
        select(Application).where(
            Application.admin_chat_id == message.chat.id,
            Application.admin_message_id == message.reply_to_message.message_id,
        )
    )


async def process_visualization(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    if message.reply_to_message is None or message.reply_to_message.from_user is None:
        return
    if message.reply_to_message.from_user.id != bot.id:
        return
    application = await find_application_by_card(session, message)
    if application is None:
        await message.reply("Не нашёл заявку. Ответьте именно на карточку с исходным фото.")
        return
    if application.state != ApplicationState.IN_WORK.value:
        await message.reply(f"Результат по заявке #{application.id} уже был отправлен.")
        return
    file_id = None
    suffix = ".jpg"
    if message.photo:
        file_id = message.photo[-1].file_id
    elif message.document and (message.document.mime_type or "").startswith("image/"):
        file_id = message.document.file_id
        suffix = Path(message.document.file_name or "visualization.jpg").suffix or ".jpg"
    if file_id is None:
        await message.reply("Пришлите изображение как фото или как графический файл.")
        return

    path = await download_file(
        bot,
        file_id,
        settings.storage_dir,
        application.id,
        "visualization",
        suffix,
    )
    application.visualization_file_id = file_id
    application.visualization_path = str(path)
    await session.commit()
    result = RESULTS[application.result_type or "fine"]
    try:
        await bot.send_photo(
            application.user_id,
            photo=FSInputFile(path),
            caption=(
                "Ваша визуализация готова 🌿\n\n"
                "Так может меняться ваше лицо через 10–15 лет, если не заниматься "
                "профилактикой с учётом вашего типа старения."
            ),
        )
        await bot.send_message(application.user_id, result.plan)
        if settings.enable_before_after:
            example = (
                settings.before_after_dir / BEFORE_AFTER_FILES[application.result_type or "fine"]
            )
            if example.exists():
                await bot.send_photo(
                    application.user_id,
                    photo=FSInputFile(example),
                    caption="Пример работы по этому типу старения: до и после.",
                )
        await bot.send_message(
            application.user_id,
            FINAL_DISCLAIMER
            + "\n\nЕсли хотите обсудить результат и записаться на диагностику, нажмите «РАЗБОР».",
            reply_markup=handoff_keyboard(application.id),
        )
    except TelegramAPIError:
        logger.exception("Не удалось отправить результат по заявке %s", application.id)
        await message.reply(
            "Не удалось отправить результат клиенту. Возможно, он заблокировал бота. "
            "Заявка остаётся в работе — попробуйте ещё раз."
        )
        return

    application.state = ApplicationState.RESULT_SENT.value
    application.result_sent_at = utcnow()
    await add_event(session, application, "result_sent")
    await session.commit()
    await message.reply(f"✅ Результат по заявке #{application.id} отправлен клиенту.")


@router.message(F.photo, F.chat.type.in_({"group", "supergroup"}))
async def admin_photo(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await process_visualization(message, bot, session, settings)


@router.message(F.document, F.chat.type.in_({"group", "supergroup"}))
async def admin_document(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    settings: Settings,
) -> None:
    await process_visualization(message, bot, session, settings)
