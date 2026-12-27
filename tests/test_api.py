
from fastapi.testclient import TestClient

from app.main import app


# Create a test client for the FastAPI application.
client = TestClient(app)


def test_root():
    """Test the root endpoint."""

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health():
    """Test the health endpoint."""

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_all_articles():
    """Test retrieving all EU AI Act articles."""

    response = client.get("/api/v1/act/articles")

    assert response.status_code == 200

    articles = response.json()

    assert len(articles) == 113


def test_get_article_5():
    """Test retrieving Article 5."""

    response = client.get("/api/v1/act/articles/5")

    assert response.status_code == 200

    article = response.json()

    assert article["article_number"] == "5"
    assert article["title"] == "Prohibited AI practices"
    assert article["text"]
    assert article["celex_id"] == "32024R1689"


def test_article_not_found():
    """Test retrieving an article that does not exist."""

    response = client.get("/api/v1/act/articles/999")

    assert response.status_code == 404


def test_search_articles():
    """Test searching articles by keyword."""

    response = client.get(
        "/api/v1/act/articles/search?q=prohibited"
    )

    assert response.status_code == 200
    assert len(response.json()) > 0


def test_search_empty_query():
    """Test searching with an empty query."""

    response = client.get(
        "/api/v1/act/articles/search?q="
    )

    assert response.status_code == 422


def test_get_versions():
    """Test retrieving saved document versions."""

    response = client.get("/api/v1/act/versions")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_monitor_check_up_to_date(monkeypatch):
    """Test monitoring API when no changes are detected."""

    async def mock_check_for_updates():
        return {
            "status": "up_to_date",
            "has_changes": False,
            "message": "No changes detected.",
            "previous_checksum": "abc123",
            "latest_checksum": "abc123",
        }

    monkeypatch.setattr(
        "app.main.check_for_updates",
        mock_check_for_updates
    )

    response = client.post(
        "/api/v1/act/monitor/check"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "up_to_date"
    assert result["has_changes"] is False
    assert result["previous_checksum"] == "abc123"
    assert result["latest_checksum"] == "abc123"


def test_monitor_check_update_available(monkeypatch):
    """Test monitoring API when changes are detected."""

    async def mock_check_for_updates():
        return {
            "status": "update_available",
            "has_changes": True,
            "message": "A change was detected.",
            "previous_checksum": "abc123",
            "latest_checksum": "xyz789",
        }

    monkeypatch.setattr(
        "app.main.check_for_updates",
        mock_check_for_updates
    )

    response = client.post(
        "/api/v1/act/monitor/check"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "update_available"
    assert result["has_changes"] is True
    assert result["previous_checksum"] == "abc123"
    assert result["latest_checksum"] == "xyz789"
