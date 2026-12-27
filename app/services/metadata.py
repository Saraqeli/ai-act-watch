
import hashlib
import json

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

METADATA_FILE = PROJECT_ROOT / "data" / "metadata.json"

CELEX_ID = "32024R1689"

SOURCE_URL = (
    "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"
)


def generate_metadata(xml_content: str) -> dict:
    """
    Generate metadata for a downloaded EU AI Act document.
    """

    document_bytes = xml_content.encode("utf-8")

    checksum = hashlib.sha256(
        document_bytes
    ).hexdigest()

    metadata = {
        "document_title": "European Union Artificial Intelligence Act",
        "celex_id": CELEX_ID,
        "source": "EUR-Lex",
        "source_url": SOURCE_URL,
        "retrieved_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "document_size_bytes": len(document_bytes),
        "sha256": checksum,
        "checksum_algorithm": "SHA-256",
    }

    return metadata


def save_metadata(
    xml_content: str,
    output_file: Path = METADATA_FILE
) -> dict:
    """
    Generate metadata and save it as JSON.
    """

    metadata = generate_metadata(xml_content)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=4
        )

    return metadata
