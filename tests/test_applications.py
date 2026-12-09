from bot.db import create_engine, create_session_factory, init_db
from bot.models import ApplicationState
from bot.services.applications import (
    add_event,
    create_application,
    get_active_application,
    get_statistics,
)


async def test_application_restart_and_statistics() -> None:
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    await init_db(engine)
    factory = create_session_factory(engine)
    async with factory() as session:
        first = await create_application(session, 100, "test", "Тест", "instagram")
        assert first.state == ApplicationState.CONSENT.value
        await add_event(session, first, "quiz_completed")
        await session.commit()

        second = await create_application(session, 100, "test", "Тест", "instagram")
        assert second.id != first.id
        active = await get_active_application(session, 100)
        assert active is not None
        assert active.id == second.id

        stats = await get_statistics(session)
        assert stats["instagram"]["start"] == 2
        assert stats["instagram"]["quiz_completed"] == 1
    await engine.dispose()
