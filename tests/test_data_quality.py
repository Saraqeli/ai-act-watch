
from app.services.articles import get_all_articles


def test_article_count():
    articles = get_all_articles()

    assert len(articles) == 113


def test_article_numbers_are_unique():
    articles = get_all_articles()

    numbers = [
        article.article_number
        for article in articles
    ]

    assert len(numbers) == len(set(numbers))


def test_all_articles_have_complete_fields():
    articles = get_all_articles()

    for article in articles:
        assert article.article_number.strip()
        assert article.title.strip()
        assert article.text.strip()


def test_article_titles_are_clean():
    articles = get_all_articles()

    for article in articles:
        assert not article.title.endswith("`")


def test_all_articles_have_provenance():
    articles = get_all_articles()

    for article in articles:
        assert article.source == "EUR-Lex"
        assert article.celex_id == "32024R1689"
        assert article.source_url.startswith(
            "https://eur-lex.europa.eu/"
        )


def test_article_5_is_present():
    articles = get_all_articles()

    article_numbers = [
        article.article_number
        for article in articles
    ]

    assert "5" in article_numbers
