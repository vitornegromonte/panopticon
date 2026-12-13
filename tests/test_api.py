import pytest
from fastapi.testclient import TestClient

from discord_analytics.api import create_app, get_service
from discord_analytics.services import AnalyticsService


@pytest.fixture
def client(db_path):
    app = create_app()
    app.dependency_overrides[get_service] = lambda: AnalyticsService(db_path)
    with TestClient(app) as test_client:
        yield test_client


def test_overview_endpoint(client, store, make_message, ms_ago):
    store.add(make_message(created_at=ms_ago(1)))
    response = client.get("/api/overview?days=7")
    assert response.status_code == 200
    body = response.json()
    assert body["total_messages"] == 1
    assert len(body["daily"]) == 7
    assert body["top_users"][0]["name"] == "Alice"


def test_member_endpoint_returns_404(client):
    response = client.get("/api/member/missing?days=7")
    assert response.status_code == 404
    assert response.json()["detail"]["error"] == "member_not_found"


def test_overview_endpoint_rejects_bad_range(client):
    response = client.get("/api/overview?days=0")
    assert response.status_code == 422


def test_eval_health_endpoint_returns_defaults(client):
    response = client.get("/api/eval-health")
    assert response.status_code == 200
    assert response.json()["scores"] == 0
