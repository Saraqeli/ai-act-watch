
import json

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from app.models.article import Article

from app.services.articles import (
    get_all_articles,
    get_article_by_number,
    search_articles,
)

from app.services.monitoring import check_for_updates

from app.services.scheduler import (
    start_scheduler,
    stop_scheduler,
)

from app.services.versioning import (
    create_snapshot,
    save_snapshot,
    list_snapshots,
    generate_change_report,
)

from app.services.reports import (
    list_change_reports,
    get_change_report,
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

METADATA_FILE = PROJECT_ROOT / "data" / "metadata.json"


# Request model for snapshot comparison
class SnapshotComparisonRequest(BaseModel):
    old_snapshot_id: str
    new_snapshot_id: str


# FastAPI application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start and stop background services with FastAPI."""

    start_scheduler()

    try:
        yield

    finally:
        stop_scheduler()


# FastAPI application
app = FastAPI(
    title="AI Act Watch",
    description=(
        "An API for accessing and searching "
        "the official European Union AI Act."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


def find_snapshot(snapshot_id: str):
    """Find a saved snapshot by its ID."""

    snapshots = list_snapshots()

    for snapshot in snapshots:
        if snapshot["snapshot_id"] == snapshot_id:
            return snapshot

    return None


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

    if not METADATA_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="Document metadata not found.",
        )

    with METADATA_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    articles = get_all_articles()

    if not articles:
        raise HTTPException(
            status_code=500,
            detail="No articles available to create a snapshot.",
        )

    snapshot = create_snapshot(
        articles=articles,
        metadata=metadata,
    )

    snapshot_path = save_snapshot(snapshot)

    return {
        "message": "Snapshot created successfully.",
        "snapshot_id": snapshot["snapshot_id"],
        "celex_id": snapshot["celex_id"],
        "recorded_at": snapshot["recorded_at"],
        "article_count": len(snapshot["articles"]),
        "file": snapshot_path.name,
    }


@app.get("/api/v1/act/versions/{snapshot_id}")
def get_version(snapshot_id: str):
    """Retrieve a specific snapshot by its ID."""

    snapshot = find_snapshot(snapshot_id)

    if snapshot is None:
        raise HTTPException(
            status_code=404,
            detail=f"Snapshot {snapshot_id} not found.",
        )

    return snapshot


@app.post("/api/v1/act/versions/compare")
def compare_versions(request: SnapshotComparisonRequest):
    """Compare two saved snapshots of the EU AI Act."""

    if request.old_snapshot_id == request.new_snapshot_id:
        raise HTTPException(
            status_code=400,
            detail="Please provide two different snapshot IDs.",
        )

    old_snapshot = find_snapshot(request.old_snapshot_id)
    new_snapshot = find_snapshot(request.new_snapshot_id)

    if old_snapshot is None:
        raise HTTPException(
            status_code=404,
            detail="Previous snapshot not found.",
        )

    if new_snapshot is None:
        raise HTTPException(
            status_code=404,
            detail="Current snapshot not found.",
        )

    report = generate_change_report(
        old_snapshot=old_snapshot,
        new_snapshot=new_snapshot,
    )

    return report


@app.get("/api/v1/act/reports")
def get_reports():
    """Retrieve summaries of all persisted change reports."""

    return list_change_reports()


@app.get("/api/v1/act/reports/{report_id}")
def retrieve_report(report_id: str):
    """Retrieve a complete persisted change report."""

    report = get_change_report(report_id)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail=f"Change report '{report_id}' not found.",
        )

    return report


@app.post("/api/v1/act/monitor/check")
async def monitor_check():
    """Check EUR-Lex for changes to the official EU AI Act."""

    try:
        result = await check_for_updates()

        return result

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        )
