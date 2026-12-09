from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


def calculate_deadline(
    now: datetime,
    timezone: str = "Europe/Moscow",
    work_start_hour: int = 10,
    work_end_hour: int = 21,
    response_hours: int = 2,
) -> datetime:
    zone = ZoneInfo(timezone)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    local_now = now.astimezone(zone)
    work_end = time(hour=work_end_hour % 24, tzinfo=zone)
    same_day_end = datetime.combine(local_now.date(), work_end)
    candidate = local_now + timedelta(hours=response_hours)

    if local_now.hour < work_start_hour:
        start = local_now.replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
        deadline = start + timedelta(hours=response_hours)
    elif candidate <= same_day_end:
        deadline = candidate
    else:
        next_day = local_now.date() + timedelta(days=1)
        start = datetime.combine(next_day, time(hour=work_start_hour), tzinfo=zone)
        deadline = start + timedelta(hours=response_hours)

    return deadline.astimezone(UTC)


def format_deadline(deadline: datetime, now: datetime, timezone: str) -> str:
    zone = ZoneInfo(timezone)
    local_deadline = deadline.astimezone(zone)
    local_now = now.astimezone(zone)
    days = (local_deadline.date() - local_now.date()).days
    time_text = local_deadline.strftime("%H:%M")
    if days == 0:
        return f"сегодня до {time_text}"
    if days == 1:
        return f"завтра до {time_text}"
    return f"{local_deadline.strftime('%d.%m')} до {time_text}"
