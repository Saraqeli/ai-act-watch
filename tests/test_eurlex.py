
import asyncio
import json
from pathlib import Path
from app.services.metadata import save_metadata

from app.services.eurlex import (
    download_ai_act,
    parse_ai_act,
    extract_articles,
)


async def main():
    print("=" * 60)
    print("AI ACT WATCH - STRUCTURED INGESTION")
    print("=" * 60)

    # 1. Download the EU AI Act
    print("\n1. Downloading the EU AI Act...")

    xml_content = await download_ai_act()
    
    metadata = save_metadata(xml_content)
    print("\nDocument metadata generated!")
    print("CELEX ID:", metadata["celex_id"])
    print("SHA-256:", metadata["sha256"])
    print("Retrieved at:", metadata["retrieved_at"])

    print("Download successful!")
    print("Document length:", len(xml_content))

    # 2. Parse the document
    print("\n2. Parsing document...")

    root = parse_ai_act(xml_content)

    print("XML parsing successful!")

    # 3. Extract articles
    print("\n3. Extracting articles...")

    articles = extract_articles(root)

    print("Articles extracted:", len(articles))

    # 4. Validate extracted articles
    print("\n4. Validating articles...")

    assert len(articles) == 113, (
        f"Expected 113 articles, found {len(articles)}"
    )

    article_numbers = [
        article.article_number
        for article in articles
    ]

    assert len(article_numbers) == len(set(article_numbers)), (
        "Duplicate article numbers detected!"
    )

    for article in articles:
        assert article.article_number
        assert article.title
        assert article.text

    print("Article count validated!")
    print("Article numbers are unique!")
    print("All articles contain required fields!")

    # 5. Inspect Article 5
    print("\n5. Checking Article 5...")

    article_5 = next(
        (
            article
            for article in articles
            if article.article_number == "5"
        ),
        None,
    )

    assert article_5 is not None, "Article 5 was not found!"

    print("Title:", article_5.title)
    print("Text length:", len(article_5.text))
    print("\nLegal text preview:\n")
    print(article_5.text[:500])

    # 6. Save articles to JSON
    print("\n6. Saving articles to JSON...")

    data_directory = Path("data")
    data_directory.mkdir(exist_ok=True)

    output_file = data_directory / "ai_act_articles.json"

    articles_data = [
        article.model_dump()
        for article in articles
    ]

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            articles_data,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("Saved successfully!")
    print("File:", output_file)

    # 7. Final result
    print("\n" + "=" * 60)
    print("STRUCTURED INGESTION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
