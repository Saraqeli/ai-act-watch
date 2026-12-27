
import json
from functools import lru_cache
from pathlib import Path

from app.models.article import Article


# Locate the project's data directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "data" / "ai_act_articles.json"


@lru_cache(maxsize=1)
def load_articles() -> list[Article]:
    """
    Load and validate all AI Act articles from the JSON file.
    """

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Article data file not found: {DATA_FILE}"
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(
            "The article JSON file must contain a list."
        )

    articles = [
        Article.model_validate(item)
        for item in data
    ]

    return articles


def get_all_articles() -> list[Article]:
    """Return all extracted articles."""

    return load_articles()


def get_article_by_number(
    article_number: str
) -> Article | None:
    """Find an article using its official number."""

    for article in load_articles():
        if article.article_number == article_number:
            return article

    return None


def search_articles(query: str) -> list[Article]:
    """Search article titles and legal text."""

    search_term = query.strip().casefold()

    if not search_term:
        return []

    results = []

    for article in load_articles():
        searchable_text = (
            article.title + " " + article.text
        ).casefold()

        if search_term in searchable_text:
            results.append(article)

    return results
