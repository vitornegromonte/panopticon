from contextlib import closing
from datetime import date, timedelta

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


def test_overview_reports_previous_window_totals(client, store, make_message, ms_ago):
    store.add(make_message(message_id="now", author_id="u1", created_at=ms_ago(1)))
    store.add(make_message(message_id="old1", author_id="u2", created_at=ms_ago(10)))
    store.add(make_message(message_id="old2", author_id="u3", created_at=ms_ago(12)))
    store.add(make_message(message_id="ancient", author_id="u4", created_at=ms_ago(40)))
    body = client.get("/api/overview?days=7").json()
    assert body["total_messages"] == 1
    assert body["previous"] == {"messages": 2, "active_users": 2, "active_channels": 1}


def test_overview_daily_series_covers_previous_window(client, store, make_message, ms_ago):
    store.add(make_message(message_id="now", created_at=ms_ago(1)))
    store.add(make_message(message_id="old", created_at=ms_ago(10)))
    body = client.get("/api/overview?days=7").json()
    assert len(body["previous_daily"]) == 7
    assert sum(point["count"] for point in body["previous_daily"]) == 1
    shifted = [
        (date.fromisoformat(point["date"]) - timedelta(days=7)).isoformat()
        for point in body["daily"]
    ]
    assert [point["date"] for point in body["previous_daily"]] == shifted


def test_member_scores_endpoint_returns_history_oldest_first(client, db_path):
    from discord_analytics.db import connect
    from discord_analytics.evaluate import VariableScore, store_scores

    with closing(connect(db_path)) as connection:
        store_scores(
            connection,
            "u1",
            200,
            300,
            [VariableScore(name="collaboration", score=5, rationale="new", evidence=[])],
            "m",
            "h",
        )
        store_scores(
            connection,
            "u1",
            100,
            200,
            [VariableScore(name="collaboration", score=2, rationale="old", evidence=[])],
            "m",
            "h",
        )
    response = client.get("/api/member/u1/scores")
    assert response.status_code == 200
    assert [point["score"] for point in response.json()] == [2, 5]


def test_member_scores_endpoint_returns_empty_list_for_unknown_member(client):
    assert client.get("/api/member/nobody/scores").json() == []


def test_old_member_link_redirects_to_dashboard_panel(client):
    response = client.get("/member?id=u1&days=7", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/?days=7&member=u1"


def test_old_network_link_redirects_to_network_section(client):
    response = client.get("/network", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/#network"
