
from pydantic import BaseModel, Field


class Article(BaseModel):
    article_number: str = Field(
        description="Official article number"
    )

    title: str = Field(
        description="Official article title"
    )

    text: str = Field(
        min_length=1,
        description="Full legal text of the article"
    )

    source: str = "EUR-Lex"

    celex_id: str = "32024R1689"

    source_url: str = (
        "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"
    )
