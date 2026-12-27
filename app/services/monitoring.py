
import asyncio
import json
import os

from datetime import datetime, timezone
from pathlib import Path

from app.models.article import Article
from app.services.articles import DATA_FILE, load_articles
from app.services.eurlex import (
    download_ai_act,
    parse_ai_act,
    extract_articles,
)
from app.services.metadata import (
    METADATA_FILE,
    generate_metadata,
)
from app.services.versioning import (
    VERSIONS_DIR,
    create_snapshot,
    save_snapshot,
    generate_change_report,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORTS_DIR = PROJECT_ROOT / "data" / "reports"

# Prevent overlapping monitoring checks within this application process.
_monitoring_lock = asyncio.Lock()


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


def load_current_articles() -> list[Article]:
    """Load the currently stored articles without using the cache."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            "Existing article data was not found. "
            "Run the initial data ingestion first."
        )

    with DATA_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(
            "The article JSON file must contain a list."
        )

    return [
        Article.model_validate(item)
        for item in data
    ]


def write_json_atomically(
    output_file: Path,
    data: dict | list,
) -> None:
    """Write JSON through a temporary file before replacing the target."""

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_file = output_file.with_name(
        output_file.name + ".tmp"
    )

    try:
        with temporary_file.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4
            )

            file.flush()
            os.fsync(file.fileno())

        os.replace(
            temporary_file,
            output_file
        )

    finally:
        if temporary_file.exists():
            temporary_file.unlink()


def save_change_report(report: dict) -> Path:
    """Save a change report without overwriting existing reports."""

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = (
        report["comparison_date"]
        .replace(":", "-")
        .replace(".", "-")
    )

    filename = (
        f"{report['celex_id']}_"
        f"{timestamp}.json"
    )

    output_file = REPORTS_DIR / filename

    write_json_atomically(
        output_file,
        report
    )

    return output_file


async def check_for_updates() -> dict:
    """
    Check EUR-Lex for changes and persist detected updates.

    Existing data is only replaced after the new document
    has been downloaded, parsed, validated and snapshotted.
    """

    async with _monitoring_lock:

        # 1. Load the currently stored document.
        current_metadata = load_current_metadata()
        current_articles = load_current_articles()

        current_checksum = current_metadata["sha256"]

        # 2. Download the latest official document.
        latest_document = await download_ai_act()

        # 3. Generate metadata for the downloaded document.
        latest_metadata = generate_metadata(
            latest_document,
            language=current_metadata.get("language", "en")
        )

        latest_checksum = latest_metadata["sha256"]

        # 4. Compare document checksums.
        has_changes = current_checksum != latest_checksum

        if not has_changes:
            return {
                "status": "up_to_date",
                "has_changes": False,
                "message": (
                    "No changes detected in the official EU AI Act document."
                ),
                "celex_id": latest_metadata["celex_id"],
                "source_url": latest_metadata["source_url"],
                "previous_checksum": current_checksum,
                "latest_checksum": latest_checksum,
                "retrieved_at": latest_metadata["retrieved_at"],
            }

        # 5. Parse and validate the new document.
        root = parse_ai_act(latest_document)

        new_articles = extract_articles(root)

        if not new_articles:
            raise ValueError(
                "No articles were extracted from the updated EU AI Act."
            )

        # Validate all extracted articles.
        new_articles = [
            Article.model_validate(
                article.model_dump()
                if hasattr(article, "model_dump")
                else article
            )
            for article in new_articles
        ]

        # 6. Preserve the previous version.
        old_snapshot = create_snapshot(
            current_articles,
            current_metadata
        )

        save_snapshot(old_snapshot)

        # 7. Create and save the new version.
        new_snapshot = create_snapshot(
            new_articles,
            latest_metadata
        )

        save_snapshot(new_snapshot)

        # 8. Generate a detailed comparison report.
        change_report = generate_change_report(
            old_snapshot,
            new_snapshot
        )

        # 9. Prepare the new current data.
        articles_data = [
            article.model_dump()
            for article in new_articles
        ]

        # Preserve the old file contents in case the second write fails.
        old_articles_content = DATA_FILE.read_bytes()
        old_metadata_content = METADATA_FILE.read_bytes()

        try:
            # 10. Update the current article dataset.
            write_json_atomically(
                DATA_FILE,
                articles_data
            )

            # 11. Update the current metadata.
            write_json_atomically(
                METADATA_FILE,
                latest_metadata
            )

        except Exception:
            # Restore the previous current data if either write fails.
            DATA_FILE.write_bytes(old_articles_content)
            METADATA_FILE.write_bytes(old_metadata_content)

            raise

        # 12. Save the change report.
        report_file = save_change_report(
            change_report
        )

        # 13. Invalidate cached articles.
        load_articles.cache_clear()

        return {
            "status": "update_persisted",
            "has_changes": True,
            "message": (
                "An EU AI Act update was detected and successfully persisted."
            ),
            "celex_id": latest_metadata["celex_id"],
            "source_url": latest_metadata["source_url"],
            "previous_checksum": current_checksum,
            "latest_checksum": latest_checksum,
            "retrieved_at": latest_metadata["retrieved_at"],
            "previous_snapshot": old_snapshot["snapshot_id"],
            "current_snapshot": new_snapshot["snapshot_id"],
            "change_report": str(report_file),
            "change_summary": change_report["summary"],
        }
