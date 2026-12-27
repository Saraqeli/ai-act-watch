
import re

import httpx
from lxml import etree

from app.models.article import Article


CELEX_ID = "32024R1689"

EUR_LEX_URL = (
    "https://publications.europa.eu/resource/celex/32024R1689"
)

SOURCE_URL = (
    "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"
)


async def download_ai_act():
    """Download the official EU AI Act."""

    headers = {
        "Accept": "application/xhtml+xml",
        "Accept-Language": "eng",
        "User-Agent": "AI-Act-Watch/1.0"
    }

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=60.0
    ) as client:

        response = await client.get(
            EUR_LEX_URL,
            headers=headers
        )

        response.raise_for_status()

        print("HTTP status:", response.status_code)
        print(
            "Content type:",
            response.headers.get("content-type")
        )
        print("Final URL:", response.url)
        print("Downloaded bytes:", len(response.content))

        if not response.content:
            raise ValueError(
                "CELLAR returned an empty document."
            )

        return response.text


def parse_ai_act(xml_content: str):
    """Parse the downloaded XHTML document."""

    parser = etree.XMLParser(
        recover=False,
        resolve_entities=False,
        no_network=True
    )

    return etree.fromstring(
        xml_content.encode("utf-8"),
        parser=parser
    )


def extract_articles(root):
    """Extract and validate individual AI Act articles."""

    articles = []

    for element in root.iter():

        if not isinstance(element.tag, str):
            continue

        element_id = element.get("id", "")

        match = re.fullmatch(
            r"art_(\d+[a-z]?)",
            element_id
        )

        if not match:
            continue

        article_number = match.group(1)

        article_text = " ".join(
            "".join(element.itertext()).split()
        )

        title = ""

        for child in element.iter():

            if not isinstance(child.tag, str):
                continue

            classes = child.get("class", "").split()

            if "oj-sti-art" in classes:
                title = " ".join(
                    "".join(child.itertext()).split()
                ).rstrip("`").strip()
                break

        article = Article(
            article_number=article_number,
            title=title,
            text=article_text,
            source="EUR-Lex",
            celex_id=CELEX_ID,
            source_url=SOURCE_URL
        )

        articles.append(article)

    return articles

