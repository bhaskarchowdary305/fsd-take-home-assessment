from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_reports_ready(client):
    body = client.get("/api/health").json()
    assert body["ready"] is True
    assert body["error"] is None


def test_list_meetings(client):
    body = client.get("/api/meetings").json()
    assert body["total"] == len(body["items"]) == 24


def test_filter_conflicts_only(client):
    items = client.get("/api/meetings",
                       params={"conflicts_only": True}).json()["items"]
    assert items
    assert all(item["conflict_fields"] for item in items)


def test_filter_by_source(client):
    items = client.get("/api/meetings",
                       params={"source": "crm_only"}).json()["items"]
    assert all(item["sources"] == ["crm"] for item in items)


def test_search(client):
    items = client.get("/api/meetings",
                       params={"search": "crestview"}).json()["items"]
    assert len(items) == 2


def test_invalid_filter_is_rejected(client):
    response = client.get("/api/meetings", params={"source": "nope"})
    assert response.status_code == 422


def test_meeting_detail_and_not_found(client):
    meeting_id = client.get("/api/meetings").json()["items"][0]["id"]
    detail = client.get(f"/api/meetings/{meeting_id}").json()
    assert detail["fields"]
    assert detail["records"]
    assert client.get("/api/meetings/missing").status_code == 404


def test_summary(client):
    body = client.get("/api/summary").json()
    assert body["matched"] + body["crm_only"] + body["calendar_only"] == (
        body["total_meetings"]
    )


def test_issues_filter_by_severity(client):
    issues = client.get("/api/issues", params={"severity": "error"}).json()
    assert all(issue["severity"] == "error" for issue in issues)


def test_sync(client):
    response = client.post("/api/sync")
    assert response.status_code == 200
    assert response.json()["total_meetings"] == 24


def test_missing_source_returns_503(tmp_path):
    settings = Settings(_env_file=None,
                        crm_data_path=tmp_path / "missing.json",
                        calendar_data_path=tmp_path / "missing.json")
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").json()["ready"] is False
        assert client.get("/api/meetings").status_code == 503
        assert client.post("/api/sync").status_code == 502
