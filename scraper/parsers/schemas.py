from datetime import datetime
from pydantic import BaseModel, Field


class NewsArticle(BaseModel):
    """A single news article with its AI-assigned significance score."""

    title: str
    url: str
    source: str | None = None
    significance_score: float = Field(ge=0.0, le=10.0)
    summary: str | None = None
    published_date: datetime | None = None
    scraped_at: datetime = Field(default_factory=datetime.now)


class ScrapeResult(BaseModel):
    """Result of a full scrape session."""

    articles: list[NewsArticle]
    scraped_at: datetime = Field(default_factory=datetime.now)
    article_count: int = 0

    @classmethod
    def from_articles(cls, articles: list[NewsArticle]) -> "ScrapeResult":
        return cls(articles=articles, article_count=len(articles))
