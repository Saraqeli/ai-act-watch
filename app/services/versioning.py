
import json
import hashlib
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

VERSIONS_DIR = PROJECT_ROOT / "data" / "versions"


def calculate_checksum(data: str) -> str:
    """Calculate the SHA-256 checksum of content."""

    return hashlib.sha256(
        data.encode("utf-8")
    ).hexdigest()


def create_snapshot(
    articles: list,
    metadata: dict
) -> dict:
    """Create a historical snapshot of the AI Act."""

    articles_data = [
        article.model_dump()
        if hasattr(article, "model_dump")
        else article
        for article in articles
    ]

    articles_json = json.dumps(
        articles_data,
        ensure_ascii=False,
        sort_keys=True
    )

    checksum = calculate_checksum(articles_json)

    snapshot = {
        "snapshot_id": checksum,
        "celex_id": metadata["celex_id"],
        "document_title": metadata["document_title"],
        "source_url": metadata["source_url"],
        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "checksum": checksum,
        "articles": articles_data
    }

    return snapshot


def write_json_atomically(
    output_file: Path,
    data: dict | list
) -> None:
    """Write JSON to a temporary file before replacing the target."""

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=output_file.parent,
            prefix=f".{output_file.name}.",
            suffix=".tmp",
            delete=False
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            json.dump(
                data,
                temporary_file,
                ensure_ascii=False,
                indent=4
            )

            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(
            temporary_path,
            output_file
        )

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()


def save_snapshot(snapshot: dict) -> Path:
    """Save a snapshot atomically without overwriting existing versions."""

    VERSIONS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (
        f"{snapshot['celex_id']}_"
        f"{snapshot['snapshot_id'][:12]}.json"
    )

    output_file = VERSIONS_DIR / filename

    if not output_file.exists():
        write_json_atomically(
            output_file,
            snapshot
        )

    return output_file


def load_snapshot(snapshot_file: Path) -> dict:
    """Load a previously saved snapshot."""

    with snapshot_file.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


def compare_snapshots(
    old_snapshot: dict,
    new_snapshot: dict
) -> dict:
    """Compare two snapshots and identify article changes."""

    old_articles = {
        article["article_number"]: article
        for article in old_snapshot["articles"]
    }

    new_articles = {
        article["article_number"]: article
        for article in new_snapshot["articles"]
    }

    old_numbers = set(old_articles.keys())
    new_numbers = set(new_articles.keys())

    added = []
    removed = []
    modified = []
    unchanged = []

    for number in sorted(old_numbers | new_numbers):

        if number not in old_numbers:
            added.append({
                "article_number": number,
                "new_article": new_articles[number]
            })

        elif number not in new_numbers:
            removed.append({
                "article_number": number,
                "old_article": old_articles[number]
            })

        else:
            old_article = old_articles[number]
            new_article = new_articles[number]

            if (
                old_article["title"] != new_article["title"]
                or old_article["text"] != new_article["text"]
            ):
                modified.append({
                    "article_number": number,
                    "old_article": old_article,
                    "new_article": new_article
                })

            else:
                unchanged.append(number)

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
        "summary": {
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "unchanged": len(unchanged)
        }
    }


def generate_change_report(
    old_snapshot: dict,
    new_snapshot: dict
) -> dict:
    """Generate a structured report comparing two snapshots."""

    changes = compare_snapshots(
        old_snapshot,
        new_snapshot
    )

    report = {
        "document": new_snapshot["document_title"],
        "celex_id": new_snapshot["celex_id"],
        "previous_snapshot": old_snapshot["snapshot_id"],
        "current_snapshot": new_snapshot["snapshot_id"],
        "comparison_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": changes["summary"],
        "changes": {
            "added": changes["added"],
            "removed": changes["removed"],
            "modified": changes["modified"],
            "unchanged": changes["unchanged"]
        }
    }

    return report


def list_snapshots() -> list[dict]:
    """Return all saved document snapshots in chronological order."""

    if not VERSIONS_DIR.exists():
        return []

    snapshots = []

    for snapshot_file in VERSIONS_DIR.glob("*.json"):
        snapshots.append(
            load_snapshot(snapshot_file)
        )

    return sorted(
        snapshots,
        key=lambda snapshot: snapshot["recorded_at"]
    )
