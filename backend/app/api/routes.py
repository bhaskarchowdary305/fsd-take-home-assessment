"""REST endpoints for the unified meeting view."""

from collections import Counter
from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.schemas import (
    HealthResponse,
    IssueOut,
    MeetingDetail,
    MeetingList,
    MeetingSummary,
    SourceFilter,
    SummaryStats,
    SyncResponse,
)
from app.services.loaders import SourceLoadError
from app.services.models import MeetingCategory, Severity, Source
from app.services.reconciler import ReconciliationResult
from app.services.store import DataNotReadyError, MeetingStore
from app.utils.text import normalize_text

router = APIRouter()

SEARCHABLE_ATTRIBUTES = ("title", "client", "company", "owner", "location")


def get_store(request: Request) -> MeetingStore:
    """Resolve the meeting store attached to the application."""
    return request.app.state.store


def get_snapshot(
    store: Annotated[MeetingStore, Depends(get_store)],
) -> ReconciliationResult:
    """Return the current snapshot or fail with 503."""
    try:
        return store.require()
    except DataNotReadyError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail=str(exc)) from exc


StoreDep = Annotated[MeetingStore, Depends(get_store)]
SnapshotDep = Annotated[ReconciliationResult, Depends(get_snapshot)]


def _matches_source(meeting: MeetingDetail, source: SourceFilter) -> bool:
    count = len(meeting.sources)
    if source == SourceFilter.BOTH:
        return count > 1
    if source == SourceFilter.CRM_ONLY:
        return meeting.sources == [Source.CRM]
    if source == SourceFilter.CALENDAR_ONLY:
        return meeting.sources == [Source.CALENDAR]
    return True


def _matches_search(meeting: MeetingDetail, query: str) -> bool:
    haystack = " ".join(
        str(getattr(meeting, attr) or "") for attr in SEARCHABLE_ATTRIBUTES
    )
    return query in normalize_text(haystack)


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health(store: StoreDep) -> HealthResponse:
    """Report liveness and whether data has been loaded."""
    result = store.result
    return HealthResponse(
        status="ok",
        ready=result is not None,
        last_synced_at=result.synced_at if result else None,
        error=store.last_error,
    )


@router.post("/sync", response_model=SyncResponse, tags=["system"])
def sync(store: StoreDep) -> SyncResponse:
    """Re-ingest both sources and rebuild the unified view."""
    try:
        result = store.sync()
    except SourceLoadError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            detail=str(exc)) from exc
    return SyncResponse(status="ok", synced_at=result.synced_at,
                        total_meetings=len(result.meetings))


@router.get("/meetings", response_model=MeetingList, tags=["meetings"])
def list_meetings(
    snapshot: SnapshotDep,
    request: Request,
    source: SourceFilter = SourceFilter.ALL,
    category: MeetingCategory | None = None,
    conflicts_only: bool = False,
    search: Annotated[str | None, Query(max_length=100)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int | None, Query(ge=1)] = None,
) -> MeetingList:
    """List unified meetings with optional filters and pagination."""
    settings = request.app.state.settings
    size = min(page_size or settings.default_page_size,
               settings.max_page_size)
    query = normalize_text(search)
    matching = [
        meeting for meeting in snapshot.meetings
        if _matches_source(meeting, source)
        and (category is None or meeting.category == category)
        and (not conflicts_only or meeting.conflict_fields)
        and (not query or _matches_search(meeting, query))
    ]
    total = len(matching)
    total_pages = max(1, ceil(total / size))
    start = (page - 1) * size
    items = [
        MeetingSummary.model_validate(meeting, from_attributes=True)
        for meeting in matching[start:start + size]
    ]
    return MeetingList(total=total, page=page, page_size=size,
                       total_pages=total_pages, items=items)


@router.get("/meetings/{meeting_id}", response_model=MeetingDetail,
            tags=["meetings"])
def get_meeting(meeting_id: str, snapshot: SnapshotDep) -> MeetingDetail:
    """Return one meeting with field-level provenance."""
    for meeting in snapshot.meetings:
        if meeting.id == meeting_id:
            return meeting
    raise HTTPException(status.HTTP_404_NOT_FOUND,
                        detail=f"Meeting '{meeting_id}' not found.")


@router.get("/issues", response_model=list[IssueOut], tags=["quality"])
def list_issues(
    snapshot: SnapshotDep,
    severity: Severity | None = None,
    source: Source | None = None,
) -> list[IssueOut]:
    """List data quality issues found during ingestion."""
    issues = [
        issue for meeting in snapshot.meetings for issue in meeting.issues
    ] + snapshot.rejected
    return [
        issue for issue in issues
        if (severity is None or issue.severity == severity)
        and (source is None or issue.source == source)
    ]


@router.get("/summary", response_model=SummaryStats, tags=["meetings"])
def summary(snapshot: SnapshotDep, request: Request) -> SummaryStats:
    """Aggregate statistics for the current snapshot."""
    meetings = snapshot.meetings
    severities = Counter(
        issue.severity
        for meeting in meetings for issue in meeting.issues
    )
    severities.update(issue.severity for issue in snapshot.rejected)
    return SummaryStats(
        total_meetings=len(meetings),
        matched=sum(len(m.sources) > 1 for m in meetings),
        crm_only=sum(m.sources == [Source.CRM] for m in meetings),
        calendar_only=sum(m.sources == [Source.CALENDAR] for m in meetings),
        with_conflicts=sum(bool(m.conflict_fields) for m in meetings),
        with_duplicates=sum(m.duplicate_count > 0 for m in meetings),
        crm_records=snapshot.crm_record_count,
        calendar_records=snapshot.calendar_record_count,
        issues_by_severity={level: severities.get(level, 0)
                            for level in Severity},
        timezone=request.app.state.settings.source_timezone,
        last_synced_at=snapshot.synced_at,
    )
