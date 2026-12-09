from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models import Application, ApplicationState, Event, utcnow

ACTIVE_STATES = (
    ApplicationState.CONSENT.value,
    ApplicationState.QUIZ.value,
    ApplicationState.TIEBREAK.value,
    ApplicationState.AWAITING_PHOTO.value,
    ApplicationState.IN_WORK.value,
    ApplicationState.RESULT_SENT.value,
    ApplicationState.HANDOFF.value,
)
CLOSED_STATES = (ApplicationState.ABANDONED.value, ApplicationState.DELETED.value)


async def get_active_application(
    session: AsyncSession,
    user_id: int,
) -> Application | None:
    statement = (
        select(Application)
        .where(Application.user_id == user_id, Application.state.in_(ACTIVE_STATES))
        .order_by(Application.id.desc())
        .limit(1)
    )
    return await session.scalar(statement)


async def create_application(
    session: AsyncSession,
    user_id: int,
    username: str | None,
    full_name: str,
    source: str,
) -> Application:
    previous = await get_active_application(session, user_id)
    if previous is not None:
        previous.state = ApplicationState.ABANDONED.value
    application = Application(
        user_id=user_id,
        username=username,
        full_name=full_name,
        source=source,
        state=ApplicationState.CONSENT.value,
        answers=[],
        scores={key: 0 for key in ("fine", "tired", "deform", "muscular")},
        tied_types=[],
    )
    session.add(application)
    await session.flush()
    await add_event(session, application, "start")
    await session.commit()
    return application


async def add_event(
    session: AsyncSession,
    application: Application,
    event_type: str,
) -> None:
    session.add(
        Event(
            application_id=application.id,
            user_id=application.user_id,
            event_type=event_type,
            source=application.source,
            created_at=utcnow(),
        )
    )


async def get_owned_application(
    session: AsyncSession,
    application_id: int,
    user_id: int,
) -> Application | None:
    return await session.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.user_id == user_id,
            Application.state.not_in(CLOSED_STATES),
        )
    )


async def get_statistics(session: AsyncSession) -> dict[str, dict[str, int]]:
    statement = (
        select(Event.source, Event.event_type, func.count(func.distinct(Event.application_id)))
        .group_by(Event.source, Event.event_type)
        .order_by(Event.source, Event.event_type)
    )
    statistics: dict[str, dict[str, int]] = {}
    for source, event_type, count in (await session.execute(statement)).all():
        statistics.setdefault(source, {})[event_type] = count
    return statistics


def touch(application: Application, timestamp: datetime | None = None) -> None:
    application.updated_at = timestamp or utcnow()
