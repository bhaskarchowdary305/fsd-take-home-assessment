"""End-to-end ingestion and reconciliation pipeline."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from app.config import Settings
from app.schemas import IssueOut, MeetingDetail
from app.services.duplicates import group_duplicates
from app.services.loaders import load_records
from app.services.matching import match_groups
from app.services.merger import build_meeting
from app.services.models import NormalizedEvent, Severity, Source
from app.services.normalizers import normalize_calendar, normalize_crm

logger = logging.getLogger(__name__)

Normalizer = Callable[[dict[str, Any], int, Settings], NormalizedEvent]


@dataclass
class ReconciliationResult:
    """Snapshot produced by one sync run."""

    meetings: list[MeetingDetail]
    rejected: list[IssueOut]
    crm_record_count: int
    calendar_record_count: int
    synced_at: datetime


def _normalize_all(records: list[Any], source: Source,
                   normalizer: Normalizer, settings: Settings
                   ) -> tuple[list[NormalizedEvent], list[IssueOut]]:
    events = []
    rejected = []
    for index, raw in enumerate(records):
        if not isinstance(raw, dict):
            rejected.append(IssueOut(
                source=source, record_id=f"{source}-row-{index}",
                field="record", severity=Severity.ERROR,
                message=f"Record is not an object: {raw!r}",
            ))
            continue
        events.append(normalizer(raw, index, settings))
    return events, rejected


def _sort_key(meeting: MeetingDetail) -> tuple:
    return (
        meeting.date is None,
        meeting.date.isoformat() if meeting.date else "",
        meeting.start.isoformat() if meeting.start else "",
        meeting.title or "",
    )


def reconcile(settings: Settings) -> ReconciliationResult:
    """Load both sources and return reconciled meetings."""
    crm_raw = load_records(settings.crm_data_path)
    calendar_raw = load_records(settings.calendar_data_path)

    crm_events, crm_rejected = _normalize_all(
        crm_raw, Source.CRM, normalize_crm, settings
    )
    calendar_events, calendar_rejected = _normalize_all(
        calendar_raw, Source.CALENDAR, normalize_calendar, settings
    )

    crm_groups = group_duplicates(crm_events, settings)
    calendar_groups = group_duplicates(calendar_events, settings)
    matches = match_groups(crm_groups, calendar_groups, settings)

    matched_crm = {id(match.crm) for match in matches}
    matched_calendar = {id(match.calendar) for match in matches}

    meetings = [
        build_meeting(match.crm, match.calendar, settings, match)
        for match in matches
    ]
    meetings.extend(
        build_meeting(group, None, settings)
        for group in crm_groups if id(group) not in matched_crm
    )
    meetings.extend(
        build_meeting(None, group, settings)
        for group in calendar_groups if id(group) not in matched_calendar
    )
    meetings.sort(key=_sort_key)

    logger.info(
        "Reconciled %d CRM and %d calendar records into %d meetings "
        "(%d matched).",
        len(crm_raw), len(calendar_raw), len(meetings), len(matches),
    )
    return ReconciliationResult(
        meetings=meetings,
        rejected=crm_rejected + calendar_rejected,
        crm_record_count=len(crm_raw),
        calendar_record_count=len(calendar_raw),
        synced_at=datetime.now(UTC),
    )
