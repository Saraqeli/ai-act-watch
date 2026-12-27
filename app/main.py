
from fastapi import FastAPI, HTTPException, Query

from app.models.article import Article
from app.services.articles import (
    get_all_articles,
    get_article_by_number,
    search_articles,
)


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
    return {
        "message": "Welcome to AI Act Watch",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health")
def health_check():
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
