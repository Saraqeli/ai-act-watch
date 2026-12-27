
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_all_articles():
    response = client.get("/api/v1/act/articles")

    assert response.status_code == 200

    articles = response.json()

    assert len(articles) == 113


def test_get_article_5():
    response = client.get("/api/v1/act/articles/5")

    assert response.status_code == 200

    article = response.json()

    assert article["article_number"] == "5"
    assert article["title"] == "Prohibited AI practices"
    assert article["text"]
    assert article["celex_id"] == "32024R1689"


def test_article_not_found():
    response = client.get("/api/v1/act/articles/999")

    assert response.status_code == 404


def test_search_articles():
    response = client.get(
        "/api/v1/act/articles/search?q=prohibited"
    )

    assert response.status_code == 200
    assert len(response.json()) > 0


def test_search_empty_query():
    response = client.get(
        "/api/v1/act/articles/search?q="
    )

    assert response.status_code == 422

def test_get_versions():
    response = client.get("/api/v1/act/versions")

    assert response.status_code == 200
    assert isinstance(response.json(), list)
