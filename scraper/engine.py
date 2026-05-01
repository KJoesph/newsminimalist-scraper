from loguru import logger
from playwright.async_api import async_playwright

from config.settings import settings
from scraper.antiscrape.browser import BrowserManager
from scraper.parsers.main_page import MainPageParser
from scraper.parsers.newsletter import NewsletterParser
from scraper.parsers.schemas import NewsArticle, ScrapeResult
from scraper.pipeline import Pipeline


class ScrapingEngine:
    """Orchestrate the full scraping workflow."""

    def __init__(self):
        self.pipeline = Pipeline()

    async def run_once(self) -> ScrapeResult:
        """Execute a single scrape session from all available sources."""
        all_articles: list[NewsArticle] = []

        # Strategy A: Browser-based scraping (primary)
        logger.info("Starting browser-based scraping...")
        browser_articles = await self._scrape_with_browser()
        all_articles.extend(browser_articles)

        # Strategy B: Newsletter archive (supplemental)
        if not all_articles:
            logger.info("Browser yielded no articles, trying newsletter...")
            newsletter_articles = self._scrape_newsletter()
            all_articles.extend(newsletter_articles)

        result = ScrapeResult.from_articles(all_articles)

        if all_articles:
            self.pipeline.process(result)
        else:
            logger.warning(
                "All scraping strategies returned 0 articles. "
                "The site structure may have changed or WAF is blocking."
            )

        return result

    async def _scrape_with_browser(self) -> list[NewsArticle]:
        """Scrape using Playwright browser automation."""
        async with BrowserManager() as browser_mgr:
            page = await browser_mgr.new_page()
            parser = MainPageParser(page)
            articles = await parser.fetch()
            await page.close()

        if articles:
            # Stream each article in real-time
            for article in articles:
                self.pipeline.stream_article(article)

        return articles

    def _scrape_newsletter(self) -> list[NewsArticle]:
        """Scrape newsletter archive as fallback."""
        parser = NewsletterParser()
        try:
            return parser.fetch_latest()
        finally:
            parser.close()
