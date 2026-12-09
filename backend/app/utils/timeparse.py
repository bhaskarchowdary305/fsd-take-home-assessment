"""Date and time parsing helpers tolerant of inconsistent formats."""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo


def parse_date(
    value: str | None, formats: list[str]
) -> tuple[date | None, str | None]:
    """Parse a date using the given formats.

    Returns the parsed date and the format that matched.
    """
    if not value:
        return None, None
    text = value.strip()
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date(), fmt
        except ValueError:
            continue
    return None, None


def parse_time(value: str | None, formats: list[str]) -> time | None:
    """Parse a time of day using the given formats."""
    if not value:
        return None
    text = value.strip()
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    return None


def parse_timestamp(value: str | None,
                    zone: ZoneInfo) -> tuple[datetime | None, bool]:
    """Parse an ISO-8601 timestamp into the given local zone.

    Returns the localized datetime and whether the input carried
    an explicit UTC offset.
    """
    if not value:
        return None, False
    text = value.strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None, False
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=zone), False
    return parsed.astimezone(zone), True


def minutes_between(left: datetime, right: datetime) -> float:
    """Absolute difference between two datetimes in minutes."""
    return abs((left - right).total_seconds()) / 60
