"""Combine matched source records into unified meetings."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.config import Settings
from app.schemas import (
    FieldStatus,
    FieldValue,
    IssueOut,
    MeetingDetail,
    RecordRole,
    SourceRecord,
)
from app.services.models import (
    EventGroup,
    MatchResult,
    MeetingCategory,
    NormalizedEvent,
    Source,
)
from app.utils.text import (
    containment,
    email_local_part,
    normalize_text,
    person_handle,
    tokenize,
)
from app.utils.timeparse import minutes_between

STATUS_GROUPS = {
    "confirmed": "active",
    "scheduled": "active",
    "completed": "active",
    "tentative": "tentative",
    "cancelled": "cancelled",
    "canceled": "cancelled",
}
TIME_DISPLAY_FORMAT = "%H:%M"
MEETING_ID_PREFIX = "mtg-"
MEETING_ID_LENGTH = 12

Comparator = Callable[[NormalizedEvent, NormalizedEvent, Settings], bool]


@dataclass(frozen=True)
class FieldSpec:
    """Describes how one unified field is extracted and compared."""

    name: str
    label: str
    extract: Callable[[NormalizedEvent], Any]
    compare: Comparator | None = None
    conflict_on_mismatch: bool = True


def _format_time(value: datetime | None) -> str | None:
    return value.strftime(TIME_DISPLAY_FORMAT) if value else None


def _client_display(event: NormalizedEvent) -> str | None:
    if event.source == Source.CRM:
        return event.client_name
    return ", ".join(sorted(
        email for email in event.attendees
        if email_local_part(email) in event.external_handles
    )) or None


def _same_text(crm: NormalizedEvent, cal: NormalizedEvent,
               _: Settings, attr: str) -> bool:
    return normalize_text(getattr(crm, attr)) == normalize_text(
        getattr(cal, attr)
    )


def _same_date(crm: NormalizedEvent, cal: NormalizedEvent,
               _: Settings) -> bool:
    return crm.meeting_date == cal.meeting_date


def _same_start(crm: NormalizedEvent, cal: NormalizedEvent,
                settings: Settings) -> bool:
    return minutes_between(crm.start, cal.start) <= (
        settings.time_conflict_tolerance_minutes
    )


def _same_mode(crm: NormalizedEvent, cal: NormalizedEvent,
               _: Settings) -> bool:
    return crm.meeting_mode == cal.meeting_mode


def _same_location(crm: NormalizedEvent, cal: NormalizedEvent,
                   settings: Settings) -> bool:
    return containment(tokenize(crm.location), tokenize(cal.location)) >= (
        settings.location_similarity_threshold
    )


def _same_status(crm: NormalizedEvent, cal: NormalizedEvent,
                 _: Settings) -> bool:
    return STATUS_GROUPS.get(crm.status, crm.status) == STATUS_GROUPS.get(
        cal.status, cal.status
    )


def _same_owner(crm: NormalizedEvent, cal: NormalizedEvent,
                _: Settings) -> bool:
    return crm.owner_handle == cal.owner_handle


def _same_client(crm: NormalizedEvent, cal: NormalizedEvent,
                 _: Settings) -> bool:
    return person_handle(crm.client_name) in cal.external_handles


FIELD_SPECS = (
    FieldSpec("title", "Title", lambda e: e.title,
              lambda c, k, s: _same_text(c, k, s, "title"),
              conflict_on_mismatch=False),
    FieldSpec("date", "Date",
              lambda e: e.meeting_date.isoformat() if e.meeting_date
              else None, _same_date),
    FieldSpec("start_time", "Start time", lambda e: _format_time(e.start),
              _same_start),
    FieldSpec("end_time", "End time", lambda e: _format_time(e.end)),
    FieldSpec("meeting_mode", "Meeting mode",
              lambda e: e.meeting_mode.value if e.meeting_mode else None,
              _same_mode),
    FieldSpec("location", "Location", lambda e: e.location, _same_location),
    FieldSpec("status", "Status", lambda e: e.status, _same_status),
    FieldSpec("client", "Client", _client_display, _same_client,
              conflict_on_mismatch=False),
    FieldSpec("company", "Company", lambda e: e.client_company),
    FieldSpec("owner", "Owner / organizer", lambda e: e.owner, _same_owner,
              conflict_on_mismatch=False),
    FieldSpec("attendees", "Attendees", lambda e: e.attendees or None),
    FieldSpec("notes", "Notes / description", lambda e: e.notes,
              lambda c, k, s: _same_text(c, k, s, "notes"),
              conflict_on_mismatch=False),
    FieldSpec("is_recurring", "Recurring", lambda e: e.is_recurring),
)


def _resolve_field(spec: FieldSpec, crm: NormalizedEvent | None,
                   cal: NormalizedEvent | None,
                   settings: Settings) -> FieldValue:
    crm_value = spec.extract(crm) if crm else None
    cal_value = spec.extract(cal) if cal else None

    if crm_value is None and cal_value is None:
        status = FieldStatus.MISSING
    elif cal_value is None:
        status = FieldStatus.CRM_ONLY
    elif crm_value is None:
        status = FieldStatus.CALENDAR_ONLY
    elif spec.compare is None or spec.compare(crm, cal, settings):
        status = FieldStatus.MATCH
    elif spec.conflict_on_mismatch:
        status = FieldStatus.CONFLICT
    else:
        status = FieldStatus.VARIANT

    prefer_calendar = spec.name in settings.calendar_priority_fields
    ordered = (
        [(Source.CALENDAR, cal_value), (Source.CRM, crm_value)]
        if prefer_calendar
        else [(Source.CRM, crm_value), (Source.CALENDAR, cal_value)]
    )
    value, source = None, None
    for candidate_source, candidate_value in ordered:
        if candidate_value is not None:
            value, source = candidate_value, candidate_source
            break

    return FieldValue(
        name=spec.name,
        label=spec.label,
        value=value,
        source=source,
        crm_value=crm_value,
        calendar_value=cal_value,
        status=status,
    )


def _meeting_id(groups: list[EventGroup]) -> str:
    keys = sorted(
        member.key for group in groups for member in group.members
    )
    digest = hashlib.sha1("|".join(keys).encode("utf-8")).hexdigest()
    return f"{MEETING_ID_PREFIX}{digest[:MEETING_ID_LENGTH]}"


def _pick(first: Any, second: Any) -> Any:
    return first if first is not None else second


def build_meeting(crm_group: EventGroup | None,
                  cal_group: EventGroup | None,
                  settings: Settings,
                  match: MatchResult | None = None) -> MeetingDetail:
    """Build a unified meeting from up to one group per source."""
    groups = [group for group in (crm_group, cal_group) if group]
    crm = crm_group.primary if crm_group else None
    cal = cal_group.primary if cal_group else None

    fields = [
        _resolve_field(spec, crm, cal, settings) for spec in FIELD_SPECS
    ]
    by_name = {field.name: field for field in fields}

    calendar_first = "start_time" in settings.calendar_priority_fields
    crm_start = crm.start if crm else None
    cal_start = cal.start if cal else None
    start = (_pick(cal_start, crm_start) if calendar_first
             else _pick(crm_start, cal_start))
    meeting_date = _pick(crm.meeting_date if crm else None,
                         cal.meeting_date if cal else None)
    category = (MeetingCategory.CLIENT
                if any(event.category == MeetingCategory.CLIENT
                       for event in (crm, cal) if event)
                else MeetingCategory.INTERNAL)

    records = []
    issues = []
    for group in groups:
        for member in group.members:
            role = (RecordRole.PRIMARY if member is group.primary
                    else RecordRole.DUPLICATE)
            records.append(SourceRecord(source=member.source,
                                        record_id=member.record_id,
                                        role=role, raw=member.raw))
            issues.extend(
                IssueOut(source=issue.source, record_id=issue.record_id,
                         field=issue.field, severity=issue.severity,
                         message=issue.message)
                for issue in member.issues
            )

    return MeetingDetail(
        id=_meeting_id(groups),
        title=by_name["title"].value,
        date=meeting_date,
        start=start,
        end=cal.end if cal else None,
        client=crm.client_name if crm else by_name["client"].value,
        company=by_name["company"].value,
        owner=by_name["owner"].value,
        location=by_name["location"].value,
        meeting_mode=by_name["meeting_mode"].value,
        status=by_name["status"].value,
        category=category,
        is_recurring=cal.is_recurring if cal else None,
        sources=[group.primary.source for group in groups],
        match_confidence=match.score if match else None,
        conflict_fields=[
            field.name for field in fields
            if field.status == FieldStatus.CONFLICT
        ],
        duplicate_count=sum(len(group.duplicates) for group in groups),
        issue_count=len(issues),
        fields=fields,
        match_breakdown=match.breakdown if match else {},
        records=records,
        issues=issues,
    )
