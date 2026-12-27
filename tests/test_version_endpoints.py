
import pytest

from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def snapshots():
    """Provide sample historical snapshots for testing."""

    old_snapshot = {
        "snapshot_id": "old_snapshot_123",
        "celex_id": "32024R1689",
        "document_title": "EU AI Act",
        "source_url": "https://example.com/old",
        "recorded_at": "2026-01-01T10:00:00+00:00",
        "checksum": "old_checksum",
        "articles": [
            {
                "article_number": "1",
                "title": "Original title",
                "text": "Original content"
            }
        ]
    }

    new_snapshot = {
        "snapshot_id": "new_snapshot_456",
        "celex_id": "32024R1689",
        "document_title": "EU AI Act",
        "source_url": "https://example.com/new",
        "recorded_at": "2026-02-01T10:00:00+00:00",
        "checksum": "new_checksum",
        "articles": [
            {
                "article_number": "1",
                "title": "Updated title",
                "text": "Updated content"
            },
            {
                "article_number": "2",
                "title": "New article",
                "text": "New content"
            }
        ]
    }

    return [old_snapshot, new_snapshot]


@pytest.fixture
def client(monkeypatch, snapshots):
    """Create a test client with mocked snapshot storage."""

    monkeypatch.setattr(
        main,
        "list_snapshots",
        lambda: snapshots
    )

    return TestClient(main.app)


def test_get_existing_snapshot(client):
    """Test retrieving an existing snapshot."""

    response = client.get(
        "/api/v1/act/versions/old_snapshot_123"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["snapshot_id"] == "old_snapshot_123"
    assert data["celex_id"] == "32024R1689"
    assert len(data["articles"]) == 1


def test_get_nonexistent_snapshot(client):
    """Test retrieving a snapshot that does not exist."""

    response = client.get(
        "/api/v1/act/versions/unknown_snapshot"
    )

    assert response.status_code == 404


def test_compare_snapshots(client):
    """Test comparing two existing snapshots."""

    response = client.post(
        "/api/v1/act/versions/compare",
        json={
            "old_snapshot_id": "old_snapshot_123",
            "new_snapshot_id": "new_snapshot_456"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["celex_id"] == "32024R1689"

    assert data["summary"]["added"] == 1
    assert data["summary"]["removed"] == 0
    assert data["summary"]["modified"] == 1
    assert data["summary"]["unchanged"] == 0


def test_compare_with_missing_old_snapshot(client):
    """Test comparison when the previous snapshot is missing."""

    response = client.post(
        "/api/v1/act/versions/compare",
        json={
            "old_snapshot_id": "unknown_snapshot",
            "new_snapshot_id": "new_snapshot_456"
        }
    )

    assert response.status_code == 404


def test_compare_with_missing_new_snapshot(client):
    """Test comparison when the current snapshot is missing."""

    response = client.post(
        "/api/v1/act/versions/compare",
        json={
            "old_snapshot_id": "old_snapshot_123",
            "new_snapshot_id": "unknown_snapshot"
        }
    )

    assert response.status_code == 404


def test_compare_snapshot_with_itself(client):
    """Test that comparing a snapshot with itself is rejected."""

    response = client.post(
        "/api/v1/act/versions/compare",
        json={
            "old_snapshot_id": "old_snapshot_123",
            "new_snapshot_id": "old_snapshot_123"
        }
    )

    assert response.status_code == 400
