
import asyncio
import json

import pytest

from app.services import monitoring


@pytest.fixture
def existing_metadata():
    """Provide sample metadata for the currently stored document."""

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
def metadata_file(tmp_path, monkeypatch, existing_metadata):
    """Create temporary metadata storage for testing."""

    file_path = tmp_path / "metadata.json"

    with file_path.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            existing_metadata,
            file
        )

    monkeypatch.setattr(
        monitoring,
        "METADATA_FILE",
        file_path
    )

    return file_path


def test_no_changes_detected(
    metadata_file,
    monkeypatch
):
    """Test monitoring when the document has not changed."""

    async def mock_download():
        return "unchanged document"

    def mock_generate_metadata(
        content,
        language="en"
    ):
        return {
            "celex_id": "32024R1689",
            "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
            "sha256": "old_checksum",
            "retrieved_at": "2026-12-27T12:00:00+00:00",
        }

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download
    )

    monkeypatch.setattr(
        monitoring,
        "generate_metadata",
        mock_generate_metadata
    )

    result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert result["status"] == "up_to_date"
    assert result["has_changes"] is False
    assert result["previous_checksum"] == "old_checksum"
    assert result["latest_checksum"] == "old_checksum"


def test_changes_detected(
    metadata_file,
    monkeypatch
):
    """Test monitoring when the document has changed."""

    async def mock_download():
        return "updated document"

    def mock_generate_metadata(
        content,
        language="en"
    ):
        return {
            "celex_id": "32024R1689",
            "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng",
            "sha256": "new_checksum",
            "retrieved_at": "2026-12-27T12:00:00+00:00",
        }

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download
    )

    monkeypatch.setattr(
        monitoring,
        "generate_metadata",
        mock_generate_metadata
    )

    result = asyncio.run(
        monitoring.check_for_updates()
    )

    assert result["status"] == "update_available"
    assert result["has_changes"] is True
    assert result["previous_checksum"] == "old_checksum"
    assert result["latest_checksum"] == "new_checksum"


def test_missing_metadata_file(
    tmp_path,
    monkeypatch
):
    """Test monitoring when no previous metadata exists."""

    missing_file = tmp_path / "missing_metadata.json"

    monkeypatch.setattr(
        monitoring,
        "METADATA_FILE",
        missing_file
    )

    with pytest.raises(
        FileNotFoundError,
        match="Existing document metadata was not found"
    ):
        asyncio.run(
            monitoring.check_for_updates()
        )


def test_download_failure(
    metadata_file,
    monkeypatch
):
    """Test monitoring when EUR-Lex cannot be reached."""

    async def mock_download():
        raise RuntimeError(
            "EUR-Lex download failed"
        )

    monkeypatch.setattr(
        monitoring,
        "download_ai_act",
        mock_download
    )

    with pytest.raises(
        RuntimeError,
        match="EUR-Lex download failed"
    ):
        asyncio.run(
            monitoring.check_for_updates()
        )
