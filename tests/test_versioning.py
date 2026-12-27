
import json
from app.services.versioning import compare_snapshots
from app.services.versioning import generate_change_report

from app.services.versioning import (
    calculate_checksum,
    create_snapshot,
    save_snapshot,
    load_snapshot
)


def test_calculate_checksum():
    checksum = calculate_checksum("AI Act")

    assert len(checksum) == 64


def test_identical_content_has_same_checksum():
    checksum_1 = calculate_checksum("Article 5")
    checksum_2 = calculate_checksum("Article 5")

    assert checksum_1 == checksum_2


def test_different_content_has_different_checksum():
    checksum_1 = calculate_checksum("Article 5")
    checksum_2 = calculate_checksum("Article 6")

    assert checksum_1 != checksum_2


def test_create_snapshot():
    articles = [
        {
            "article_number": "5",
            "title": "Prohibited AI practices",
            "text": "Example legal text"
        }
    ]

    metadata = {
        "celex_id": "32024R1689",
        "document_title": "European Union Artificial Intelligence Act",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"
    }

    snapshot = create_snapshot(
        articles,
        metadata
    )

    assert snapshot["celex_id"] == "32024R1689"
    assert len(snapshot["articles"]) == 1
    assert len(snapshot["checksum"]) == 64


def test_save_and_load_snapshot(tmp_path):
    snapshot = {
        "snapshot_id": "test123",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "checksum": "test123",
        "articles": []
    }

    from app.services import versioning

    original_directory = versioning.VERSIONS_DIR

    try:
        versioning.VERSIONS_DIR = tmp_path

        saved_file = save_snapshot(snapshot)

        loaded_snapshot = load_snapshot(saved_file)

        assert loaded_snapshot == snapshot

    finally:
        versioning.VERSIONS_DIR = original_directory

def test_compare_snapshots_detects_added_article():

    old_snapshot = {
        "articles": []
    }

    new_snapshot = {
        "articles": [
            {
                "article_number": "1",
                "title": "New article",
                "text": "New legal text"
            }
        ]
    }

    result = compare_snapshots(
        old_snapshot,
        new_snapshot
    )

    assert result["summary"]["added"] == 1
    assert result["summary"]["removed"] == 0


def test_compare_snapshots_detects_removed_article():

    old_snapshot = {
        "articles": [
            {
                "article_number": "1",
                "title": "Old article",
                "text": "Old legal text"
            }
        ]
    }

    new_snapshot = {
        "articles": []
    }

    result = compare_snapshots(
        old_snapshot,
        new_snapshot
    )

    assert result["summary"]["removed"] == 1


def test_compare_snapshots_detects_modified_article():

    old_snapshot = {
        "articles": [
            {
                "article_number": "5",
                "title": "Prohibited practices",
                "text": "Old legal text"
            }
        ]
    }

    new_snapshot = {
        "articles": [
            {
                "article_number": "5",
                "title": "Prohibited practices",
                "text": "Updated legal text"
            }
        ]
    }

    result = compare_snapshots(
        old_snapshot,
        new_snapshot
    )

    assert result["summary"]["modified"] == 1


def test_compare_snapshots_detects_unchanged_article():

    article = {
        "article_number": "5",
        "title": "Prohibited practices",
        "text": "Legal text"
    }

    old_snapshot = {
        "articles": [article]
    }

    new_snapshot = {
        "articles": [article.copy()]
    }

    result = compare_snapshots(
        old_snapshot,
        new_snapshot
    )

    assert result["summary"]["unchanged"] == 1

def test_generate_change_report():

    old_snapshot = {
        "snapshot_id": "version1",
        "document_title": "AI Act",
        "celex_id": "32024R1689",
        "articles": [
            {
                "article_number": "5",
                "title": "Article 5",
                "text": "Old text"
            }
        ]
    }

    new_snapshot = {
        "snapshot_id": "version2",
        "document_title": "AI Act",
        "celex_id": "32024R1689",
        "articles": [
            {
                "article_number": "5",
                "title": "Article 5",
                "text": "Updated text"
            }
        ]
    }

    report = generate_change_report(
        old_snapshot,
        new_snapshot
    )

    assert report["celex_id"] == "32024R1689"
    assert report["previous_snapshot"] == "version1"
    assert report["current_snapshot"] == "version2"
    assert report["summary"]["modified"] == 1

