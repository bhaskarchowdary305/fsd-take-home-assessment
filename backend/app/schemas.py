"""Pydantic models exposed through the REST API."""

from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.services.models import MeetingCategory, Severity, Source


class FieldStatus(StrEnum):
    """How the two sources relate for a single field."""

    MATCH = "match"
    CONFLICT = "conflict"
    VARIANT = "variant"
    CRM_ONLY = "crm_only"
    CALENDAR_ONLY = "calendar_only"
    MISSING = "missing"


class RecordRole(StrEnum):
    """Role of a source record within a unified meeting."""

    PRIMARY = "primary"
    DUPLICATE = "duplicate"


class SourceFilter(StrEnum):
    """Filter meetings by which sources contributed."""

    ALL = "all"
    BOTH = "both"
    CRM_ONLY = "crm_only"
    CALENDAR_ONLY = "calendar_only"


class FieldValue(BaseModel):
    """A unified field with the value from each source."""

    name: str
    label: str
    value: Any = None
    source: Source | None = None
    crm_value: Any = None
    calendar_value: Any = None
    status: FieldStatus


class IssueOut(BaseModel):
    """A data quality finding on a source record."""

    source: Source
    record_id: str
    field: str
    severity: Severity
    message: str


class SourceRecord(BaseModel):
    """A raw upstream record that contributed to a meeting."""

    source: Source
    record_id: str
    role: RecordRole
    raw: dict[str, Any]


class MeetingSummary(BaseModel):
    """Compact meeting representation for list views."""

    id: str
    title: str | None
    date: date | None
    start: datetime | None
    end: datetime | None
    client: str | None
    company: str | None
    owner: str | None
    location: str | None
    meeting_mode: str | None
    status: str | None
    category: MeetingCategory
    is_recurring: bool | None
    sources: list[Source]
    match_confidence: float | None
    conflict_fields: list[str]
    duplicate_count: int
    issue_count: int


class MeetingDetail(MeetingSummary):
    """Full meeting representation with field provenance."""

    fields: list[FieldValue]
    match_breakdown: dict[str, float] = Field(default_factory=dict)
    records: list[SourceRecord]
    issues: list[IssueOut]


class MeetingList(BaseModel):
    """One page of meetings plus pagination metadata."""

    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[MeetingSummary]


class SummaryStats(BaseModel):
    """Aggregate figures describing the last sync."""

    total_meetings: int
    matched: int
    crm_only: int
    calendar_only: int
    with_conflicts: int
    with_duplicates: int
    crm_records: int
    calendar_records: int
    issues_by_severity: dict[Severity, int]
    timezone: str
    last_synced_at: datetime | None


class SyncResponse(BaseModel):
    """Result of triggering a re-sync."""

    status: str
    synced_at: datetime
    total_meetings: int


class HealthResponse(BaseModel):
    """Service liveness and data readiness."""

    status: str
    ready: bool
    last_synced_at: datetime | None
    error: str | None = None
