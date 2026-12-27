
import json

import pytest

from app.services import versioning

from app.services.versioning import (
    calculate_checksum,
    create_snapshot,
    save_snapshot,
    load_snapshot,
    compare_snapshots,
    generate_change_report,
)


@pytest.fixture
def snapshot_directory(tmp_path, monkeypatch):
    """Use isolated temporary storage for snapshot tests."""

    monkeypatch.setattr(
        versioning,
        "VERSIONS_DIR",
        tmp_path
    )

    return tmp_path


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
    assert snapshot["snapshot_id"] == snapshot["checksum"]


def test_save_and_load_snapshot(snapshot_directory):
    snapshot = {
        "snapshot_id": "test123",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "checksum": "test123",
        "articles": []
    }

    saved_file = save_snapshot(snapshot)

    loaded_snapshot = load_snapshot(saved_file)

    assert loaded_snapshot == snapshot
    assert saved_file.exists()


def test_save_snapshot_does_not_overwrite_existing_version(
    snapshot_directory
):
    snapshot = {
        "snapshot_id": "test123",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "checksum": "test123",
        "articles": []
    }

    saved_file = save_snapshot(snapshot)

    original_content = saved_file.read_text(
        encoding="utf-8"
    )

    modified_snapshot = snapshot.copy()
    modified_snapshot["document_title"] = "Modified title"

    second_file = save_snapshot(modified_snapshot)

    assert second_file == saved_file
    assert saved_file.read_text(
        encoding="utf-8"
    ) == original_content


def test_snapshot_is_written_as_valid_json(snapshot_directory):
    snapshot = {
        "snapshot_id": "test123",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "checksum": "test123",
        "articles": []
    }

    saved_file = save_snapshot(snapshot)

    with saved_file.open(
        "r",
        encoding="utf-8"
    ) as file:
        loaded_data = json.load(file)

    assert loaded_data == snapshot


def test_atomic_write_preserves_existing_file_on_failure(
    snapshot_directory,
    monkeypatch
):
    output_file = snapshot_directory / "snapshot.json"

    original_data = {
        "version": "original"
    }

    output_file.write_text(
        json.dumps(original_data),
        encoding="utf-8"
    )

    def failing_replace(source, destination):
        raise OSError("Simulated replacement failure")

    monkeypatch.setattr(
        versioning.os,
        "replace",
        failing_replace
    )

    with pytest.raises(
        OSError,
        match="Simulated replacement failure"
    ):
        versioning.write_json_atomically(
            output_file,
            {"version": "updated"}
        )

    with output_file.open(
        "r",
        encoding="utf-8"
    ) as file:
        restored_data = json.load(file)

    assert restored_data == original_data

    temporary_files = list(
        snapshot_directory.glob("*.tmp")
    )

    assert temporary_files == []


def test_list_snapshots_returns_chronological_order(
    snapshot_directory
):
    later_snapshot = {
        "snapshot_id": "later",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-02-01T00:00:00+00:00",
        "checksum": "later",
        "articles": []
    }

    earlier_snapshot = {
        "snapshot_id": "earlier",
        "celex_id": "32024R1689",
        "document_title": "AI Act",
        "source_url": "https://example.com",
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "checksum": "earlier",
        "articles": []
    }

    save_snapshot(later_snapshot)
    save_snapshot(earlier_snapshot)

    snapshots = versioning.list_snapshots()

    assert len(snapshots) == 2
    assert snapshots[0]["snapshot_id"] == "earlier"
    assert snapshots[1]["snapshot_id"] == "later"


def test_list_snapshots_returns_empty_list_when_directory_missing(
    tmp_path,
    monkeypatch
):
    missing_directory = tmp_path / "missing"

    monkeypatch.setattr(
        versioning,
        "VERSIONS_DIR",
        missing_directory
    )

    assert versioning.list_snapshots() == []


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


def test_compare_snapshots_detects_modified_title():
    old_snapshot = {
        "articles": [
            {
                "article_number": "5",
                "title": "Old title",
                "text": "Same legal text"
            }
        ]
    }

    new_snapshot = {
        "articles": [
            {
                "article_number": "5",
                "title": "New title",
                "text": "Same legal text"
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
