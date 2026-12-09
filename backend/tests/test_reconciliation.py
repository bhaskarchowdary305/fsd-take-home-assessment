import pytest

from app.schemas import FieldStatus
from app.services.models import Source
from app.services.reconciler import reconcile


def _field(meeting, name):
    return next(field for field in meeting.fields if field.name == name)


def _record_ids(meeting):
    return {record.record_id for record in meeting.records}


@pytest.mark.parametrize("crm_id, calendar_id", [
    ("CRM-1001", "CAL-A1"),
    ("CRM-1004", "CAL-A4"),
    ("CRM-1006", "CAL-A7"),
    ("CRM-1007", "CAL-A8"),
    ("CRM-1008", "CAL-A9"),
    ("CRM-1013", "CAL-A14"),
    ("CRM-1017", "CAL-A20"),
    ("CRM-1019", "CAL-A22"),
])
def test_records_for_same_meeting_are_merged(by_record, crm_id,
                                             calendar_id):
    assert by_record[crm_id] is by_record[calendar_id]


@pytest.mark.parametrize("record_id", ["CRM-1003", "CRM-1010", "CRM-1020",
                                       "CAL-A3", "CAL-A11", "CAL-A18",
                                       "CAL-A19"])
def test_unmatched_records_stay_single_source(by_record, record_id):
    assert len(by_record[record_id].sources) == 1


def test_total_meeting_count(result):
    assert len(result.meetings) == 24


def test_intra_source_duplicate_is_attached_not_dropped(by_record):
    meeting = by_record["CRM-1005"]
    assert _record_ids(meeting) == {"CRM-1005", "CAL-A5", "CAL-A6"}
    assert meeting.duplicate_count == 1


def test_recurring_instances_are_not_duplicates(by_record):
    assert by_record["CAL-A3"] is not by_record["CAL-A18"]


def test_location_and_mode_conflict_is_flagged(by_record):
    meeting = by_record["CRM-1002"]
    assert set(meeting.conflict_fields) == {"location", "meeting_mode"}
    location = _field(meeting, "location")
    assert location.source == Source.CALENDAR
    assert location.crm_value == "NYC Office - 30th Floor"


def test_time_conflict_is_flagged(by_record):
    assert "start_time" in by_record["CRM-1016"].conflict_fields


def test_utc_timestamp_is_converted_to_source_timezone(by_record):
    meeting = by_record["CAL-A4"]
    assert meeting.start.hour == 15
    assert "start_time" in meeting.conflict_fields


def test_cancelled_status_conflict_is_flagged(by_record):
    meeting = by_record["CRM-1009"]
    status = _field(meeting, "status")
    assert status.status == FieldStatus.CONFLICT
    assert status.value == "cancelled"


def test_missing_crm_time_is_filled_from_calendar(by_record):
    start = _field(by_record["CRM-1007"], "start_time")
    assert start.status == FieldStatus.CALENDAR_ONLY
    assert start.value == "15:00"


def test_malformed_date_is_recovered_and_reported(by_record):
    meeting = by_record["CRM-1008"]
    assert meeting.date.isoformat() == "2025-03-15"
    assert any(issue.field == "meeting_date" for issue in meeting.issues)


def test_invalid_attendee_email_is_reported(by_record):
    issues = by_record["CAL-A16"].issues
    assert any("raj.patel[at]atlasvc.com" in issue.message
               for issue in issues)


def test_meeting_ids_are_stable(settings, result):
    again = reconcile(settings)
    assert [m.id for m in again.meetings] == [m.id for m in result.meetings]


def test_non_object_records_are_rejected(make_settings):
    settings = make_settings(["not a record"], [])
    outcome = reconcile(settings)
    assert outcome.meetings == []
    assert len(outcome.rejected) == 1


def test_record_without_date_is_kept_unmatched(make_settings):
    crm = [{"crm_id": "X-1", "subject": "No date", "meeting_date": None}]
    outcome = reconcile(make_settings(crm, []))
    assert len(outcome.meetings) == 1
    assert outcome.meetings[0].date is None
