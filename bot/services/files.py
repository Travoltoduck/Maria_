from pathlib import Path
from uuid import uuid4

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models import Application


async def download_file(
    bot: Bot,
    file_id: str,
    storage_dir: Path,
    application_id: int,
    prefix: str,
    suffix: str = ".jpg",
) -> Path:
    directory = storage_dir / str(application_id)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{prefix}_{uuid4().hex}{suffix}"
    await bot.download(file_id, destination=destination)
    return destination


def remove_application_files(application: Application) -> None:
    for raw_path in (application.original_path, application.visualization_path):
        if raw_path:
            Path(raw_path).unlink(missing_ok=True)
    application.original_path = None
    application.visualization_path = None
    application.original_file_id = None
    application.visualization_file_id = None


async def remove_all_user_files(session: AsyncSession, user_id: int) -> None:
    applications = await session.scalars(select(Application).where(Application.user_id == user_id))
    for application in applications:
        remove_application_files(application)
        application.state = "deleted"
