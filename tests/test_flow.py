from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot.config import Settings
from bot.db import create_engine, create_session_factory, init_db
from bot.handlers.admin import process_visualization
from bot.handlers.user import (
    accept_consent,
    answer_question,
    handoff_callback,
    receive_photo,
    start,
)
from bot.models import ApplicationState
from bot.services.applications import get_active_application, get_statistics


def callback(user, message, data: str):
    return SimpleNamespace(
        data=data,
        from_user=user,
        message=message,
        answer=AsyncMock(),
    )


async def test_complete_user_and_admin_flow(tmp_path) -> None:
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    await init_db(engine)
    factory = create_session_factory(engine)
    settings = Settings(
        bot_token="123456:dummy",
        admin_chat_id=-100123,
        storage_dir=tmp_path,
        before_after_dir=tmp_path,
        enable_before_after=False,
    )
    user = SimpleNamespace(id=1001, username="test_user", full_name="Тест")
    chat = SimpleNamespace(id=1001, type="private")

    async with factory() as session:
        user_message = SimpleNamespace(
            from_user=user,
            chat=chat,
            text="/start instagram",
            answer=AsyncMock(),
        )
        await start(user_message, session, settings)
        application = await get_active_application(session, user.id)
        assert application is not None
        application_id = application.id
        assert application.source == "instagram"

        bot_message = SimpleNamespace(edit_text=AsyncMock(), answer=AsyncMock())
        await accept_consent(callback(user, bot_message, f"consent:{application_id}"), session)
        await session.refresh(application)
        assert application.state == ApplicationState.QUIZ.value

        for question_index in range(8):
            await answer_question(
                callback(user, bot_message, f"q:{application_id}:{question_index}:A"),
                session,
            )
        await session.refresh(application)
        assert application.state == ApplicationState.AWAITING_PHOTO.value
        assert application.result_type == "fine"

        user_bot = SimpleNamespace(
            download=AsyncMock(),
            send_photo=AsyncMock(
                return_value=SimpleNamespace(
                    chat=SimpleNamespace(id=settings.admin_chat_id),
                    message_id=777,
                )
            ),
        )
        photo_message = SimpleNamespace(
            from_user=user,
            photo=[SimpleNamespace(file_id="original-file")],
            answer=AsyncMock(),
        )
        await receive_photo(photo_message, user_bot, session, settings)
        await session.refresh(application)
        assert application.state == ApplicationState.IN_WORK.value
        assert application.admin_message_id == 777

        admin_bot = SimpleNamespace(
            id=123456,
            download=AsyncMock(),
            send_photo=AsyncMock(),
            send_message=AsyncMock(),
        )
        admin_message = SimpleNamespace(
            chat=SimpleNamespace(id=settings.admin_chat_id),
            reply_to_message=SimpleNamespace(
                message_id=777,
                from_user=SimpleNamespace(id=123456),
            ),
            photo=[SimpleNamespace(file_id="visualization-file")],
            document=None,
            reply=AsyncMock(),
        )
        await process_visualization(admin_message, admin_bot, session, settings)
        await session.refresh(application)
        assert application.state == ApplicationState.RESULT_SENT.value
        assert admin_bot.send_photo.await_count == 1
        assert admin_bot.send_message.await_count == 2

        await handoff_callback(
            callback(user, bot_message, f"handoff:{application_id}"),
            admin_bot,
            session,
            settings,
        )
        await session.refresh(application)
        assert application.state == ApplicationState.HANDOFF.value

        stats = await get_statistics(session)
        assert stats["instagram"] == {
            "start": 1,
            "quiz_completed": 1,
            "photo_received": 1,
            "result_sent": 1,
            "handoff": 1,
        }
    await engine.dispose()
