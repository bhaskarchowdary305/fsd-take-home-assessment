"""Map raw CRM and calendar records onto `NormalizedEvent`."""

import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.config import Settings
from app.services.models import (
    MeetingCategory,
    MeetingMode,
    NormalizedEvent,
    Severity,
    Source,
)
from app.utils.text import (
    email_domain,
    email_local_part,
    is_valid_email,
    normalize_text,
    person_handle,
)
from app.utils.timeparse import parse_date, parse_time, parse_timestamp

MINUTE_PRECISION_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")

CRM_MODE_MAP = {
    "in person": MeetingMode.IN_PERSON,
    "virtual": MeetingMode.VIRTUAL,
}
CRM_INTERNAL_TYPE = "internal"


def _clean(value: Any) -> str | None:
    """Return a stripped string, or None for empty values."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def infer_mode(location: str | None,
               settings: Settings) -> MeetingMode | None:
    """Infer the meeting mode from a free-text location."""
    text = normalize_text(location)
    if not text:
        return None
    if any(keyword in text for keyword in settings.virtual_location_keywords):
        return MeetingMode.VIRTUAL
    return MeetingMode.IN_PERSON


def _parse_created(value: Any, zone: ZoneInfo) -> datetime | None:
    created, _ = parse_timestamp(_clean(value), zone)
    return created


def _record_id(raw: dict[str, Any], key: str, source: Source,
               index: int) -> tuple[str, bool]:
    record_id = _clean(raw.get(key))
    if record_id:
        return record_id, True
    return f"{source}-row-{index}", False


def normalize_crm(raw: dict[str, Any], index: int,
                  settings: Settings) -> NormalizedEvent:
    """Normalize a single CRM record."""
    zone = ZoneInfo(settings.source_timezone)
    record_id, has_id = _record_id(raw, "crm_id", Source.CRM, index)

    raw_date = _clean(raw.get("meeting_date"))
    meeting_date, date_format = parse_date(raw_date,
                                           settings.crm_date_formats)
    raw_time = _clean(raw.get("meeting_time"))
    meeting_time = parse_time(raw_time, settings.crm_time_formats)

    start = None
    if meeting_date and meeting_time:
        start = datetime.combine(meeting_date, meeting_time, tzinfo=zone)

    client_name = _clean(raw.get("client_name"))
    client_company = _clean(raw.get("client_company"))
    meeting_type = normalize_text(raw.get("meeting_type")).replace("-", " ")
    location = _clean(raw.get("location"))
    is_internal = meeting_type == CRM_INTERNAL_TYPE or (
        client_name is None and client_company is None
    )
    meeting_mode = (CRM_MODE_MAP.get(meeting_type)
                    or infer_mode(location, settings))
    owner = _clean(raw.get("relationship_owner"))

    event = NormalizedEvent(
        source=Source.CRM,
        record_id=record_id,
        title=_clean(raw.get("subject")),
        meeting_date=meeting_date,
        start=start,
        end=None,
        client_name=client_name,
        client_company=client_company,
        owner=owner,
        owner_handle=person_handle(owner) or None,
        attendees=[],
        external_handles=set(),
        external_domains=set(),
        location=location,
        meeting_mode=meeting_mode,
        category=(MeetingCategory.INTERNAL if is_internal
                  else MeetingCategory.CLIENT),
        status=normalize_text(raw.get("status")) or None,
        notes=_clean(raw.get("notes")),
        is_recurring=None,
        created_at=_parse_created(raw.get("created_at"), zone),
        raw=raw,
    )

    if not has_id:
        event.add_issue("crm_id", Severity.WARNING,
                        "Missing record ID; a positional ID was assigned.")
    if not event.title:
        event.add_issue("subject", Severity.WARNING, "Missing subject.")
    if raw_date is None:
        event.add_issue("meeting_date", Severity.ERROR,
                        "Missing meeting date; record cannot be matched.")
    elif meeting_date is None:
        event.add_issue("meeting_date", Severity.ERROR,
                        f"Unparseable meeting date '{raw_date}'.")
    elif date_format != settings.crm_date_formats[0]:
        event.add_issue(
            "meeting_date", Severity.WARNING,
            f"Non-standard date '{raw_date}' interpreted as "
            f"{meeting_date.isoformat()}.",
        )
    if raw_time is None:
        event.add_issue("meeting_time", Severity.WARNING,
                        "Missing meeting time; matched on date only.")
    elif meeting_time is None:
        event.add_issue("meeting_time", Severity.ERROR,
                        f"Unparseable meeting time '{raw_time}'.")
    if not is_internal and client_name is None:
        event.add_issue("client_name", Severity.WARNING,
                        "Client meeting without a client name.")
    if normalize_text(client_name) in settings.placeholder_client_names:
        event.add_issue(
            "client_name", Severity.INFO,
            f"Placeholder client name '{client_name}'; not used for "
            "matching.",
        )
    if meeting_type and meeting_type not in CRM_MODE_MAP and (
            meeting_type != CRM_INTERNAL_TYPE):
        event.add_issue("meeting_type", Severity.WARNING,
                        f"Unknown meeting type '{raw.get('meeting_type')}'.")
    return event


def normalize_calendar(raw: dict[str, Any], index: int,
                       settings: Settings) -> NormalizedEvent:
    """Normalize a single calendar record."""
    zone = ZoneInfo(settings.source_timezone)
    internal_domain = settings.internal_email_domain.lower()
    record_id, has_id = _record_id(raw, "event_id", Source.CALENDAR, index)

    raw_start = _clean(raw.get("start_time"))
    raw_end = _clean(raw.get("end_time"))
    start, start_has_offset = parse_timestamp(raw_start, zone)
    end, end_has_offset = parse_timestamp(raw_end, zone)

    raw_attendees = raw.get("attendees")
    attendee_values = raw_attendees if isinstance(raw_attendees, list) else []
    attendees: list[str] = []
    invalid_attendees: list[str] = []
    for value in attendee_values:
        text = _clean(value)
        if text is None:
            continue
        if is_valid_email(text):
            attendees.append(text.lower())
        else:
            invalid_attendees.append(text)

    external = [
        email for email in attendees
        if email_domain(email) != internal_domain
    ]
    organizer = _clean(raw.get("organizer"))
    organizer_valid = is_valid_email(organizer)
    location = _clean(raw.get("location"))

    event = NormalizedEvent(
        source=Source.CALENDAR,
        record_id=record_id,
        title=_clean(raw.get("title")),
        meeting_date=start.date() if start else None,
        start=start,
        end=end,
        client_name=None,
        client_company=None,
        owner=organizer,
        owner_handle=(email_local_part(organizer) if organizer_valid
                      else None),
        attendees=attendees,
        external_handles={email_local_part(email) for email in external},
        external_domains={email_domain(email) for email in external},
        location=location,
        meeting_mode=infer_mode(location, settings),
        category=(MeetingCategory.CLIENT if external or invalid_attendees
                  else MeetingCategory.INTERNAL),
        status=normalize_text(raw.get("status")) or None,
        notes=_clean(raw.get("description")),
        is_recurring=(raw.get("is_recurring")
                      if isinstance(raw.get("is_recurring"), bool) else None),
        created_at=_parse_created(raw.get("created_at"), zone),
        raw=raw,
    )

    if not has_id:
        event.add_issue("event_id", Severity.WARNING,
                        "Missing record ID; a positional ID was assigned.")
    if not event.title:
        event.add_issue("title", Severity.WARNING, "Missing title.")
    if raw_start is None or start is None:
        event.add_issue("start_time", Severity.ERROR,
                        f"Missing or unparseable start time '{raw_start}'.")
    if raw_end is not None and end is None:
        event.add_issue("end_time", Severity.ERROR,
                        f"Unparseable end time '{raw_end}'.")
    for field_name, raw_value, has_offset in (
        ("start_time", raw_start, start_has_offset),
        ("end_time", raw_end, end_has_offset),
    ):
        if has_offset:
            event.add_issue(
                field_name, Severity.INFO,
                f"Timestamp '{raw_value}' carries a UTC offset unlike "
                f"other records; converted to {settings.source_timezone}.",
            )
        if raw_value and MINUTE_PRECISION_PATTERN.match(raw_value):
            event.add_issue(
                field_name, Severity.INFO,
                f"Timestamp '{raw_value}' is missing seconds.",
            )
    if start and end and end < start:
        event.add_issue("end_time", Severity.ERROR,
                        "End time is before start time.")
    if not isinstance(raw_attendees, list):
        event.add_issue("attendees", Severity.WARNING,
                        "Attendees field is missing or not a list.")
    elif not attendee_values:
        event.add_issue("attendees", Severity.WARNING,
                        "Attendee list is empty.")
    for value in invalid_attendees:
        event.add_issue("attendees", Severity.WARNING,
                        f"Invalid attendee email '{value}'.")
    if organizer and not organizer_valid:
        event.add_issue("organizer", Severity.WARNING,
                        f"Invalid organizer email '{organizer}'.")
    if location is None:
        event.add_issue("location", Severity.INFO, "Missing location.")
    if event.notes is None:
        event.add_issue("description", Severity.INFO,
                        "Missing description.")
    return event
