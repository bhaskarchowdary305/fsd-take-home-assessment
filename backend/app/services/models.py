"""Internal domain models shared by the reconciliation pipeline."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any


class Source(StrEnum):
    """Upstream system a record originated from."""

    CRM = "crm"
    CALENDAR = "calendar"


class Severity(StrEnum):
    """Severity of a data quality finding."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class MeetingCategory(StrEnum):
    """Whether a meeting involves an external client."""

    CLIENT = "client"
    INTERNAL = "internal"


class MeetingMode(StrEnum):
    """How a meeting is attended."""

    IN_PERSON = "in_person"
    VIRTUAL = "virtual"


@dataclass(frozen=True)
class DataIssue:
    """A data quality problem found on a single source record."""

    source: Source
    record_id: str
    field: str
    severity: Severity
    message: str


@dataclass
class NormalizedEvent:
    """A source record mapped onto a common shape."""

    source: Source
    record_id: str
    title: str | None
    meeting_date: date | None
    start: datetime | None
    end: datetime | None
    client_name: str | None
    client_company: str | None
    owner: str | None
    owner_handle: str | None
    attendees: list[str]
    external_handles: set[str]
    external_domains: set[str]
    location: str | None
    meeting_mode: MeetingMode | None
    category: MeetingCategory
    status: str | None
    notes: str | None
    is_recurring: bool | None
    created_at: datetime | None
    raw: dict[str, Any]
    issues: list[DataIssue] = field(default_factory=list)

    @property
    def key(self) -> str:
        """Globally unique reference to this record."""
        return f"{self.source}:{self.record_id}"

    def add_issue(self, field_name: str, severity: Severity,
                  message: str) -> None:
        """Attach a data quality issue to this record."""
        self.issues.append(
            DataIssue(self.source, self.record_id, field_name, severity,
                      message)
        )


@dataclass
class EventGroup:
    """One or more same-source records judged to be the same meeting."""

    primary: NormalizedEvent
    duplicates: list[NormalizedEvent] = field(default_factory=list)

    @property
    def members(self) -> list[NormalizedEvent]:
        """All records in the group, primary first."""
        return [self.primary, *self.duplicates]


@dataclass
class MatchResult:
    """Outcome of pairing a CRM group with a calendar group."""

    crm: EventGroup
    calendar: EventGroup
    score: float
    breakdown: dict[str, float]
