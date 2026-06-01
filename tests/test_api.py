import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.storage import Storage


@pytest.fixture
def client():
    app = create_app(storage=Storage(":memory:"), base_url="http://t.est")
    with TestClient(app, follow_redirects=False) as c:
        yield c


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_shorten_returns_slug(client):
    res = client.post("/shorten", json={"url": "https://example.com/page"})
    assert res.status_code == 201
    body = res.json()
    assert body["slug"]
    assert body["short_url"] == f"http://t.est/{body['slug']}"
    assert body["target"] == "https://example.com/page"


def test_shorten_rejects_non_url(client):
    res = client.post("/shorten", json={"url": "not-a-url"})
    assert res.status_code == 422


def test_follow_redirects_and_counts(client):
    slug = client.post("/shorten", json={"url": "https://example.com/docs"}).json()["slug"]

    res = client.get(f"/{slug}")
    assert res.status_code == 307
    assert res.headers["location"] == "https://example.com/docs"

    client.get(f"/{slug}")  # second click
    stats = client.get(f"/{slug}/stats").json()
    assert stats["clicks"] == 2
    assert len(stats["recent_visits"]) == 2


def test_unknown_slug_is_404(client):
    assert client.get("/zzzzz").status_code == 404
    assert client.get("/!!!/stats").status_code == 404


def test_rate_limit_kicks_in(client):
    # Capacity is 20; the 21st request within the same tick should be blocked.
    codes = [
        client.post("/shorten", json={"url": "https://example.com"}).status_code
        for _ in range(25)
    ]
    assert 429 in codes
    assert codes.count(201) <= 20
