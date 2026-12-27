
import json

from pathlib import Path

from app.services.eurlex import download_ai_act
from app.services.metadata import (
    METADATA_FILE,
    generate_metadata,
)


def load_current_metadata() -> dict:
    """Load metadata of the currently stored EU AI Act."""

    if not METADATA_FILE.exists():
        raise FileNotFoundError(
            "Existing document metadata was not found. "
            "Run the initial data ingestion first."
        )

    with METADATA_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


async def check_for_updates() -> dict:
    """
    Download the latest EU AI Act and check for document changes.

    The existing stored data is not modified by this function.
    """

    # Load metadata of the currently stored document.
    current_metadata = load_current_metadata()

    current_checksum = current_metadata["sha256"]

    # Download the latest official document.
    latest_document = await download_ai_act()

    # Generate metadata for the downloaded document.
    latest_metadata = generate_metadata(
        latest_document,
        language=current_metadata.get("language", "en")
    )

    latest_checksum = latest_metadata["sha256"]

    # Compare the document checksums.
    has_changes = current_checksum != latest_checksum

    if has_changes:
        status = "update_available"
        message = "A change in the official EU AI Act document was detected."
    else:
        status = "up_to_date"
        message = "No changes detected in the official EU AI Act document."

    return {
        "status": status,
        "has_changes": has_changes,
        "message": message,
        "celex_id": latest_metadata["celex_id"],
        "source_url": latest_metadata["source_url"],
        "previous_checksum": current_checksum,
        "latest_checksum": latest_checksum,
        "retrieved_at": latest_metadata["retrieved_at"],
    }
