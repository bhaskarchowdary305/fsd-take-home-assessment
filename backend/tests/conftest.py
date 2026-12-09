import json

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.reconciler import reconcile


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture(scope="session")
def result(settings):
    return reconcile(settings)


@pytest.fixture(scope="session")
def by_record(result):
    index = {}
    for meeting in result.meetings:
        for record in meeting.records:
            index[record.record_id] = meeting
    return index


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def make_settings(tmp_path):
    def _make(crm_records, calendar_records):
        crm_path = tmp_path / "crm.json"
        calendar_path = tmp_path / "calendar.json"
        crm_path.write_text(json.dumps(crm_records), encoding="utf-8")
        calendar_path.write_text(json.dumps(calendar_records),
                                 encoding="utf-8")
        return Settings(_env_file=None, crm_data_path=crm_path,
                        calendar_data_path=calendar_path)
    return _make
