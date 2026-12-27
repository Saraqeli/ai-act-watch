
import json

import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.services import reports


client = TestClient(app)


@pytest.fixture
def report_directory(tmp_path, monkeypatch):
    """Create isolated storage for change report tests."""

    monkeypatch.setattr(
        reports,
        "REPORTS_DIR",
        tmp_path
    )

    return tmp_path


@pytest.fixture
def sample_report():
    """Provide a sample persisted legal change report."""

    return {
        "document": "European Union Artificial Intelligence Act",
        "celex_id": "32024R1689",
        "previous_snapshot": "previous123",
        "current_snapshot": "current456",
        "comparison_date": "2026-12-27T12:00:00+00:00",
        "summary": {
            "added": 1,
            "removed": 0,
            "modified": 2,
            "unchanged": 110
        },
        "changes": {
            "added": [
                {
                    "article_number": "114",
                    "new_article": {
                        "article_number": "114",
                        "title": "New article",
                        "text": "New legal text"
                    }
                }
            ],
            "removed": [],
            "modified": [],
            "unchanged": ["1", "2"]
        }
    }


def save_test_report(directory, filename, report):
    """Save a sample report to the temporary report directory."""

    report_file = directory / filename

    report_file.write_text(
        json.dumps(report),
        encoding="utf-8"
    )

    return report_file


def test_get_reports_empty(report_directory):
    """Test retrieving reports when no reports exist."""

    response = client.get(
        "/api/v1/act/reports"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_reports(report_directory, sample_report):
    """Test retrieving summaries of persisted reports."""

    save_test_report(
        report_directory,
        "report_001.json",
        sample_report
    )

    response = client.get(
        "/api/v1/act/reports"
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 1
    assert result[0]["report_id"] == "report_001"
    assert result[0]["celex_id"] == "32024R1689"
    assert result[0]["summary"]["modified"] == 2

    assert "changes" not in result[0]


def test_get_reports_returns_newest_first(
    report_directory,
    sample_report
):
    """Test that reports are sorted by comparison date."""

    older_report = sample_report.copy()
    older_report["comparison_date"] = (
        "2026-12-26T12:00:00+00:00"
    )

    newer_report = sample_report.copy()
    newer_report["comparison_date"] = (
        "2026-12-27T12:00:00+00:00"
    )

    save_test_report(
        report_directory,
        "older.json",
        older_report
    )

    save_test_report(
        report_directory,
        "newer.json",
        newer_report
    )

    response = client.get(
        "/api/v1/act/reports"
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 2
    assert result[0]["report_id"] == "newer"
    assert result[1]["report_id"] == "older"


def test_get_report_by_id(
    report_directory,
    sample_report
):
    """Test retrieving one complete change report."""

    save_test_report(
        report_directory,
        "report_001.json",
        sample_report
    )

    response = client.get(
        "/api/v1/act/reports/report_001"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["celex_id"] == "32024R1689"
    assert result["previous_snapshot"] == "previous123"
    assert result["current_snapshot"] == "current456"

    assert result["summary"]["added"] == 1
    assert result["summary"]["modified"] == 2

    assert len(result["changes"]["added"]) == 1


def test_get_report_not_found(report_directory):
    """Test retrieving a report that does not exist."""

    response = client.get(
        "/api/v1/act/reports/nonexistent"
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "report_id",
    [
        "../metadata",
        "..",
        "",
    ]
)
def test_invalid_report_id(report_directory, report_id):
    """Test that invalid report identifiers are rejected."""

    result = reports.get_change_report(report_id)

    assert result is None


def test_get_report_rejects_file_extension(
    report_directory,
    sample_report
):
    """Test that report IDs cannot include file extensions."""

    save_test_report(
        report_directory,
        "report_001.json",
        sample_report
    )

    result = reports.get_change_report(
        "report_001.json"
    )

    assert result is None
