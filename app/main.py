
import json

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

from app.models.article import Article

from app.services.articles import (
    get_all_articles,
    get_article_by_number,
    search_articles,
)

from app.services.versioning import (
    create_snapshot,
    save_snapshot,
    list_snapshots,
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

METADATA_FILE = PROJECT_ROOT / "data" / "metadata.json"


# FastAPI application
app = FastAPI(
    title="AI Act Watch",
    description=(
        "An API for accessing and searching "
        "the official European Union AI Act."
    ),
    version="1.0.0",
)


@app.get("/")
def root():
    """Return API information."""

    return {
        "message": "Welcome to AI Act Watch",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health")
def health_check():
    """Check whether the API is running."""

    return {
        "status": "healthy"
    }


@app.get(
    "/api/v1/act/articles",
    response_model=list[Article],
)
def list_articles():
    """Retrieve all EU AI Act articles."""

    return get_all_articles()


@app.get(
    "/api/v1/act/articles/search",
    response_model=list[Article],
)
def search(
    q: str = Query(
        ...,
        min_length=1,
        description="Keyword to search in article titles and text",
    )
):
    """Search the EU AI Act."""

    return search_articles(q)


@app.get(
    "/api/v1/act/articles/{article_number}",
    response_model=Article,
)
def retrieve_article(article_number: str):
    """Retrieve one article by its official number."""

    article = get_article_by_number(article_number)

    if article is None:
        raise HTTPException(
            status_code=404,
            detail=f"Article {article_number} not found.",
        )

    return article


@app.get("/api/v1/act/versions")
def get_versions():
    """Retrieve the history of saved document snapshots."""

    snapshots = list_snapshots()

    return [
        {
            "snapshot_id": snapshot["snapshot_id"],
            "celex_id": snapshot["celex_id"],
            "document_title": snapshot["document_title"],
            "recorded_at": snapshot["recorded_at"],
            "checksum": snapshot["checksum"],
            "article_count": len(snapshot["articles"]),
        }
        for snapshot in snapshots
    ]


@app.post("/api/v1/act/versions")
def create_version():
    """Create and save a snapshot of the current EU AI Act."""

    # Check whether metadata exists.
    if not METADATA_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="Document metadata not found.",
        )

    # Load document metadata.
    with METADATA_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    # Load the current articles.
    articles = get_all_articles()

    if not articles:
        raise HTTPException(
            status_code=500,
            detail="No articles available to create a snapshot.",
        )

    # Create a snapshot from the current data.
    snapshot = create_snapshot(
        articles=articles,
        metadata=metadata,
    )

    # Save the snapshot to the versions directory.
    snapshot_path = save_snapshot(snapshot)

    return {
        "message": "Snapshot created successfully.",
        "snapshot_id": snapshot["snapshot_id"],
        "celex_id": snapshot["celex_id"],
        "recorded_at": snapshot["recorded_at"],
        "article_count": len(snapshot["articles"]),
        "file": snapshot_path.name,
    }
