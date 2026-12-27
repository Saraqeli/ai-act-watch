
import asyncio
import json

import pytest

from app.services import monitoring, versioning


@pytest.fixture
def existing_metadata():
    """Provide metadata for the currently stored EU AI Act."""

    return {
        "document_title": "European Union Artificial Intelligence Act",
        "celex_id": "32024R1689",
        "source": "EUR-Lex",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
        "language": "en",
        "publication_date": "2024-07-12",
        "version_type": "original_official_journal",
        "retrieved_at": "2026-12-27T10:00:00+00:00",
        "document_size_bytes": 1000,
        "sha256": "old_checksum",
        "checksum_algorithm": "SHA-256",
    }


@pytest.fixture
def existing_articles():
    """Provide sample articles for the currently stored document."""

    return [
        {
            "article_number": "1",
            "title": "Subject matter",
            "text": "Original article text.",
            "source": "EUR-Lex",
            "celex_id": "32024R1689",
            "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
        }
    ]


@pytest.fixture
def monitoring_files(
    tmp_path,
    monkeypatch,
    existing_metadata,
    existing_articles,
):
    """Create isolated temporary storage for monitoring tests."""

    metadata_file = tmp_path / "metadata.json"
    data_file = tmp_path / "ai_act_articles.json"
    versions_dir = tmp_path / "versions"
    reports_dir = tmp_path / "reports"

    metadata_file.write_text(
        json.dumps(existing_metadata),
        encoding="utf-8",
    )

    data_file.write_text(
        json.dumps(existing_articles),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        monitoring,
        "METADATA_FILE",
        metadata_file,
    )

    monkeypatch.setattr(
        monitoring,
        "DATA_FILE",
        data_file,
    )

    monkeypatch.setattr(
        monitoring,
        "VERSIONS_DIR",
        versions_dir,
    )

    monkeypatch.setattr(
        monitoring,
        "REPORTS_DIR",
        reports_dir,
    )

    monkeypatch.setattr(
    versioning,
    "VERSIONS_DIR",
    versions_dir
   )

    return {
        "metadata_file": metadata_file,
        "data_file": data_file,
        "versions_dir": versions_dir,
        "reports_dir": reports_dir,
    }


@pytest.fixture
def updated_document():
    """Provide a valid sample updated article."""

    return [
        {
            "article_number": "1",
            "title": "Subject matter",
            "text": "Updated article text.",
            "source": "EUR-Lex",
            "celex_id": "32024R1689",
            "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
        }
    ]


@pytest.fixture
def updated_metadata():
    """Provide metadata for an updated EU AI Act document."""

    return {
        "document_title": "European Union Artificial Intelligence Act",
        "celex_id": "32024R1689",
        "source": "EUR-Lex",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
        "language": "en",
        "publication_date": "2024-07-12",
        "version_type": "original_official_journal",
        "retrieved_at": "2026-12-27T12:00:00+00:00",
        "document_size_bytes": 1200,
        "sha256": "new_checksum",
        "checksum_algorithm": "SHA-256",
    }


def configure_updated_document(
    monkeypatch,
    updated_metadata,
    updated_document,
):
    """Mock downloading, metadata generation and document parsing."""

    async def mock_download():
        return "<updated-document/>"

    def mock_generate_metadata(
        content,
        language="en",
    ):
        return updated_metadata

    def mock_parse(content):
        return object()

    def mock_extract(root):
        return updated_document

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download,
    )

    monkeypatch.setattr(
        monitoring,
        "generate_metadata",
        mock_generate_metadata,
    )

    monkeypatch.setattr(
        monitoring,
        "parse_ai_act",
        mock_parse,
    )

    monkeypatch.setattr(
        monitoring,
        "extract_articles",
        mock_extract,
    )


def test_no_changes_detected(
    monitoring_files,
    monkeypatch,
    existing_metadata,
):
    """Test monitoring when the document has not changed."""

    async def mock_download():
        return "unchanged document"

    def mock_generate_metadata(
        content,
        language="en",
    ):
        metadata = existing_metadata.copy()
        metadata["retrieved_at"] = "2026-12-27T12:00:00+00:00"
        return metadata

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download,
    )

    monkeypatch.setattr(
        monitoring,
        "generate_metadata",
        mock_generate_metadata,
    )

    result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert result["status"] == "up_to_date"
    assert result["has_changes"] is False
    assert result["previous_checksum"] == "old_checksum"
    assert result["latest_checksum"] == "old_checksum"

    assert not monitoring_files["versions_dir"].exists()
    assert not monitoring_files["reports_dir"].exists()


def test_changes_detected_and_persisted(
    monitoring_files,
    monkeypatch,
    updated_metadata,
    updated_document,
):
    """Test detection and persistence of a new document version."""

    configure_updated_document(
        monkeypatch,
        updated_metadata,
        updated_document,
    )

    result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert result["status"] == "update_persisted"
    assert result["has_changes"] is True

    assert result["previous_checksum"] == "old_checksum"
    assert result["latest_checksum"] == "new_checksum"

    assert result["previous_snapshot"] is not None
    assert result["current_snapshot"] is not None

    # Both historical snapshots should be saved.
    snapshots = list(
        monitoring_files["versions_dir"].glob("*.json")
    )

    assert len(snapshots) == 2

    # A change report should be generated.
    reports = list(
        monitoring_files["reports_dir"].glob("*.json")
    )

    assert len(reports) == 1

    with reports[0].open(
        "r",
        encoding="utf-8",
    ) as file:
        report = json.load(file)

    assert report["summary"]["modified"] == 1

    # The current article dataset should contain the updated article.
    with monitoring_files["data_file"].open(
        "r",
        encoding="utf-8",
    ) as file:
        articles = json.load(file)

    assert articles[0]["text"] == "Updated article text."

    # The current metadata should contain the new checksum.
    with monitoring_files["metadata_file"].open(
        "r",
        encoding="utf-8",
    ) as file:
        metadata = json.load(file)

    assert metadata["sha256"] == "new_checksum"


def test_missing_metadata_file(
    tmp_path,
    monkeypatch,
):
    """Test monitoring when no previous metadata exists."""

    missing_file = tmp_path / "missing_metadata.json"

    monkeypatch.setattr(
        monitoring,
        "METADATA_FILE",
        missing_file,
    )

    with pytest.raises(
        FileNotFoundError,
        match="Existing document metadata was not found",
    ):
        asyncio.run(
            monitoring.check_for_updates()
        )


def test_download_failure(
    monitoring_files,
    monkeypatch,
):
    """Test monitoring when EUR-Lex cannot be reached."""

    async def mock_download():
        raise RuntimeError(
            "EUR-Lex download failed"
        )

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download,
    )

    with pytest.raises(
        RuntimeError,
        match="EUR-Lex download failed",
    ):
        asyncio.run(
            monitoring.check_for_updates()
        )

    # Existing data must remain unchanged.
    metadata = json.loads(
        monitoring_files["metadata_file"].read_text(
            encoding="utf-8"
        )
    )

    assert metadata["sha256"] == "old_checksum"


def test_invalid_document_does_not_modify_existing_data(
    monitoring_files,
    monkeypatch,
    updated_metadata,
):
    """Test that invalid XML cannot overwrite existing data."""

    original_articles = (
        monitoring_files["data_file"].read_bytes()
    )

    original_metadata = (
        monitoring_files["metadata_file"].read_bytes()
    )

    async def mock_download():
        return "invalid XML"

    def mock_generate_metadata(
        content,
        language="en",
    ):
        return updated_metadata

    def mock_parse(content):
        raise ValueError("Invalid XML document")

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download,
    )

    monkeypatch.setattr(
        monitoring,
        "generate_metadata",
        mock_generate_metadata,
    )

    monkeypatch.setattr(
        monitoring,
        "parse_ai_act",
        mock_parse,
    )

    with pytest.raises(
        ValueError,
        match="Invalid XML document",
    ):
        asyncio.run(
            monitoring.check_for_updates()
        )

    assert (
        monitoring_files["data_file"].read_bytes()
        == original_articles
    )

    assert (
        monitoring_files["metadata_file"].read_bytes()
        == original_metadata
    )

    assert not monitoring_files["versions_dir"].exists()


def test_repeated_update_does_not_create_duplicate_snapshots(
    monitoring_files,
    monkeypatch,
    updated_metadata,
    updated_document,
):
    """Test that the same update is not persisted twice."""

    configure_updated_document(
        monkeypatch,
        updated_metadata,
        updated_document,
    )

    # First check: an update should be persisted.
    first_result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert first_result["status"] == "update_persisted"

    snapshots_after_first_check = list(
        monitoring_files["versions_dir"].glob("*.json")
    )

    assert len(snapshots_after_first_check) == 2

    # Second check: the current checksum now matches EUR-Lex.
    second_result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert second_result["status"] == "up_to_date"
    assert second_result["has_changes"] is False

    snapshots_after_second_check = list(
        monitoring_files["versions_dir"].glob("*.json")
    )

    assert len(snapshots_after_second_check) == 2
