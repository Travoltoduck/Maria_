from datetime import datetime
from zoneinfo import ZoneInfo

from bot.services.working_time import calculate_deadline, format_deadline

ZONE = ZoneInfo("Europe/Moscow")


def local(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=ZONE)


def test_deadline_during_working_hours() -> None:
    now = local(2026, 12, 9, 12)
    deadline = calculate_deadline(now)
    assert deadline.astimezone(ZONE) == local(2026, 12, 9, 14)
    assert format_deadline(deadline, now, "Europe/Moscow") == "сегодня до 14:00"


def test_early_morning_moves_to_work_start() -> None:
    now = local(2026, 12, 9, 8)
    deadline = calculate_deadline(now)
    assert deadline.astimezone(ZONE) == local(2026, 12, 9, 12)


def test_evening_moves_to_next_working_day() -> None:
    now = local(2026, 12, 9, 20, 30)
    deadline = calculate_deadline(now)
    assert deadline.astimezone(ZONE) == local(2026, 12, 10, 12)
    assert format_deadline(deadline, now, "Europe/Moscow") == "завтра до 12:00"


def test_exactly_two_hours_before_close_stays_same_day() -> None:
    now = local(2026, 12, 9, 19)
    deadline = calculate_deadline(now)
    assert deadline.astimezone(ZONE) == local(2026, 12, 9, 21)
