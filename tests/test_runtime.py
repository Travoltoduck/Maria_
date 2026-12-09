from bot.config import Settings
from bot.db import create_engine, create_session_factory
from bot.runtime import create_dispatcher


async def test_routers_can_be_used_by_multiple_webhook_requests(tmp_path) -> None:
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    factory = create_session_factory(engine)
    settings = Settings(
        bot_token="123456:dummy",
        storage_dir=tmp_path,
        before_after_dir=tmp_path,
    )

    first = create_dispatcher(settings, factory)
    second = create_dispatcher(settings, factory)

    assert first is not second
    await engine.dispose()
