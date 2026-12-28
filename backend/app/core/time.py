"""Time handling: UTC storage, Asia/Riyadh business reporting (spec rule 3)."""
from __future__ import annotations
from datetime import date, datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    BUSINESS_TZ = ZoneInfo("Asia/Riyadh")
except Exception:  # tzdata missing on slim images: Saudi is fixed UTC+3 (no DST)
    BUSINESS_TZ = timezone(timedelta(hours=3), "Asia/Riyadh")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def business_today(moment: datetime | None = None) -> date:
    return (moment or now_utc()).astimezone(BUSINESS_TZ).date()


def to_business(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(BUSINESS_TZ)


def business_day_bounds(day: date) -> tuple[datetime, datetime]:
    """[start_of_day, next_day) in business timezone (aware UTC instants)."""
    start = datetime.combine(day, time.min, tzinfo=BUSINESS_TZ)
    return start, start + timedelta(days=1)


def parse_business_date(value) -> date:
    if isinstance(value, datetime):
        return to_business(value).date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])
