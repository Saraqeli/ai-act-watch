
import hashlib
import json

from app.services.metadata import (
    generate_metadata,
    save_metadata,
)


def test_metadata_contains_celex_id():
    metadata = generate_metadata("<document>AI Act</document>")

    assert metadata["celex_id"] == "32024R1689"


def test_metadata_contains_sha256():
    content = "<document>AI Act</document>"

    metadata = generate_metadata(content)

    expected_hash = hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()

    assert metadata["sha256"] == expected_hash


def test_checksum_is_64_characters():
    metadata = generate_metadata("Test document")

    assert len(metadata["sha256"]) == 64


def test_metadata_contains_source():
    metadata = generate_metadata("Test document")

    assert metadata["source"] == "EUR-Lex"
    assert metadata["source_url"].startswith(
        "https://eur-lex.europa.eu/"
    )


def test_metadata_is_saved_to_json(tmp_path):
    content = "<document>AI Act</document>"

    output_file = tmp_path / "metadata.json"

    metadata = save_metadata(
        content,
        output_file
    )

    assert output_file.exists()

    with output_file.open(
        "r",
        encoding="utf-8"
    ) as file:
        saved_metadata = json.load(file)

    assert saved_metadata["sha256"] == metadata["sha256"]
    assert saved_metadata["celex_id"] == "32024R1689"


def test_document_size_is_recorded():
    content = "AI Act"

    metadata = generate_metadata(content)

    assert metadata["document_size_bytes"] == len(
        content.encode("utf-8")
    )
