"""Tests for HTML/API parsing logic using sample data."""

from datetime import datetime
from bs4 import BeautifulSoup

from scraper.parsers.schemas import NewsArticle, ScrapeResult
from scraper.parsers.main_page import MainPageParser


# Sample HTML simulating what the rendered page might look like
SAMPLE_HTML = """
<div>
    <article>
        <h2><a href="https://example.com/news/1">Major Climate Accord Signed</a></h2>
        <span class="source">Reuters</span>
        <span class="score">8.5 / 10</span>
        <p>Global leaders signed a landmark climate agreement...</p>
        <time datetime="2026-04-28">April 28, 2026</time>
    </article>
    <article>
        <h2><a href="https://example.com/news/2">Tech Giant Announces Breakthrough</a></h2>
        <span class="source">Bloomberg</span>
        <span class="score">7.2 / 10</span>
        <p>A major technology company revealed a new AI chip...</p>
        <time datetime="2026-04-28">April 28, 2026</time>
    </article>
</div>
"""


def test_parse_article_from_html():
    """Test that articles are correctly extracted from HTML."""
    helper = _parser_helper()
    soup = BeautifulSoup(SAMPLE_HTML, "lxml")
    articles = helper._parse_dom(soup)

    assert len(articles) == 2
    assert articles[0].title == "Major Climate Accord Signed"
    assert articles[0].url == "https://example.com/news/1"
    assert articles[0].source == "Reuters"
    assert articles[0].significance_score == 8.5
    assert articles[0].summary is not None
    assert articles[0].published_date is not None


def test_parse_score():
    """Test score extraction from text."""
    helper = _parser_helper()

    class MockElement:
        def get_text(self):
            return "Score: 9.2 / 10 This is a significant event"

        def find(self, *args, **kwargs):
            return None

        def find_all(self, *args, **kwargs):
            return []

        def get(self, key, default=None):
            return default

        def find_next_sibling(self, *args, **kwargs):
            return None

    score = helper._extract_score(MockElement())
    assert score == 9.2


def test_parse_score_no_match():
    """Test that missing score defaults to 0."""
    helper = _parser_helper()

    class MockElement:
        def get_text(self):
            return "Just a news headline without a score"

        def find(self, *args, **kwargs):
            return None

        def find_all(self, *args, **kwargs):
            return []

        def get(self, key, default=None):
            return default

        def find_next_sibling(self, *args, **kwargs):
            return None

    score = helper._extract_score(MockElement())
    assert score == 0.0


def test_scrape_result_model():
    """Test ScrapeResult creation."""
    articles = [
        NewsArticle(
            title="Test Article",
            url="https://example.com",
            significance_score=9.0,
        )
    ]
    result = ScrapeResult.from_articles(articles)
    assert result.article_count == 1
    assert result.articles[0].title == "Test Article"


def test_article_score_validation():
    """Test that score is bounded [0, 10]."""
    article = NewsArticle(
        title="High Score",
        url="https://example.com",
        significance_score=10.0,
    )
    assert article.significance_score == 10.0


def test_article_defaults():
    """Test default values for optional fields."""
    article = NewsArticle(
        title="Minimal",
        url="https://example.com",
        significance_score=0.0,
    )
    assert article.source is None
    assert article.summary is None
    assert article.published_date is None
    assert article.scraped_at is not None


def _parser_helper():
    """Create a MainPageParser with a mock page for testing parse methods."""
    # We only test the parsing methods, not the async fetch
    parser = MainPageParser.__new__(MainPageParser)
    return parser


if __name__ == "__main__":
    test_parse_article_from_html()
    test_parse_score()
    test_parse_score_no_match()
    test_scrape_result_model()
    test_article_score_validation()
    test_article_defaults()
    print("All tests passed!")
