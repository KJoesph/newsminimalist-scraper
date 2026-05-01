import re
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from loguru import logger
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from config.settings import settings
from scraper.parsers.schemas import NewsArticle


class MainPageParser:
    """Parse the newsminimalist.com main news page.

    The site uses Next.js with client-side rendering. Data is fetched
    dynamically via internal API calls. We try multiple strategies:
      1. Wait for DOM to render and extract from HTML
      2. Intercept network requests to find the JSON data API
      3. Fall back to reading __NEXT_DATA__ or RSC payload
    """

    def __init__(self, page: Page):
        self.page = page

    async def fetch(self) -> list[NewsArticle]:
        """Navigate to /api/news (bypasses WAF) and extract articles."""
        url = settings.DATA_URL
        logger.info(f"Fetching news from {url}")

        # Strategy 1: Try DOM-based extraction
        articles = await self._dom_extraction(url)
        if articles:
            return articles

        # Strategy 2: Try API interception on retry
        articles = await self._api_interception(url)
        if articles:
            return articles

        logger.warning("All extraction strategies failed")
        return []

    async def _dom_extraction(self, url: str) -> list[NewsArticle]:
        """Extract articles from rendered DOM."""
        ok = await self._navigate_with_timeout(url)
        if not ok:
            return []

        html = await self.page.content()
        soup = BeautifulSoup(html, "lxml")
        articles = self._parse_dom(soup)

        if articles:
            logger.success(f"DOM extraction: found {len(articles)} articles")
        return articles

    async def _api_interception(self, url: str) -> list[NewsArticle]:
        """Enable request interception and look for JSON API responses."""
        api_responses = []

        async def handle_response(response):
            content_type = response.headers.get("content-type", "")
            if "json" in content_type and (
                "news" in response.url.lower() or "article" in response.url.lower()
            ):
                try:
                    data = await response.json()
                    api_responses.append(data)
                except Exception:
                    pass

        self.page.on("response", handle_response)
        ok = await self._navigate_with_timeout(url)
        if not ok:
            return []

        await self.page.wait_for_timeout(3000)

        for data in api_responses:
            articles = self._parse_api_data(data)
            if articles:
                logger.success(
                    f"API interception: found {len(articles)} articles"
                )
                return articles
        return []

    async def _navigate_with_timeout(self, url: str) -> bool:
        """Navigate and wait for content to render."""
        try:
            response = await self.page.goto(url, wait_until="domcontentloaded")
            if response and response.status == 429:
                logger.warning("Rate limited (429) on data route")
                return False
            # Wait for content — adjust selectors as needed
            try:
                await self.page.wait_for_selector(
                    "article, [class*=news], [class*=card], [class*=item], "
                    "main a, [data-testid], [role=article]",
                    timeout=8000,
                )
            except PlaywrightTimeout:
                logger.debug("No known article selector found, using full HTML")
            await self.page.wait_for_timeout(2000)
            return True
        except Exception as e:
            logger.error(f"Navigation to data route failed: {e}")
            return False

    def _parse_dom(self, soup: BeautifulSoup) -> list[NewsArticle]:
        """Extract articles from rendered HTML.

        Adapt selectors based on actual site structure.
        """
        articles = []

        # Try multiple possible container selectors
        containers = (
            soup.select("article")
            or soup.select("[class*=news-item]")
            or soup.select("[class*=card]")
            or soup.select("[class*=post]")
            or soup.select("main a")
            or soup.select("tr")
        )

        seen = set()
        for container in containers:
            article = self._extract_from_element(container, soup)
            if article and article.title not in seen:
                seen.add(article.title)
                articles.append(article)

        return articles

    def _extract_from_element(
        self, element, soup: BeautifulSoup
    ) -> NewsArticle | None:
        """Try to extract a single article from an HTML element."""
        title_el = (
            element.find(["h1", "h2", "h3", "h4"])
            or element.find(class_=re.compile(r"(title|heading|name)", re.I))
            or element.find("a")
        )
        if not title_el:
            return None

        title = title_el.get_text(strip=True)
        if not title or len(title) < 5:
            return None

        # URL
        link = title_el if title_el.name == "a" else title_el.find("a")
        href = link.get("href") if link else None
        url = ""
        if href:
            url = urljoin("https://www.newsminimalist.com", href)

        # Score: look for a number (0-10) near the element
        score = self._extract_score(element)

        # Source
        source = self._extract_source(element)

        # Summary / description
        summary = self._extract_summary(element)

        # Date
        published_date = self._extract_date(element)

        if url.startswith("https://www.newsminimalist.com"):
            url = ""

        return NewsArticle(
            title=title,
            url=url,
            source=source,
            significance_score=score,
            summary=summary,
            published_date=published_date,
        )

    def _extract_score(self, element) -> float:
        """Extract the significance score."""
        text = element.get_text()
        # Look for patterns like "8.5", "Score: 7", etc.
        patterns = [
            re.search(r"(\d+(?:\.\d+)?)\s*/\s*10", text),
            re.search(r"(?:score|rating|significance)[:\s]*(\d+(?:\.\d+)?)", text, re.I),
            re.search(r"(\d+(?:\.\d+)?)\s*●", text),
        ]
        for m in patterns:
            if m:
                val = float(m.group(1))
                return min(val, 10.0)
        return 0.0

    def _extract_source(self, element) -> str | None:
        """Extract news source."""
        text = element.get_text()
        # Common source indicators
        sources = [
            "Reuters", "AP", "Associated Press", "BBC", "CNN", "NBC",
            "ABC", "CBS", "NPR", "Bloomberg", "Financial Times", "FT",
            "Wall Street Journal", "WSJ", "Washington Post", "WP",
            "New York Times", "NYT", "The Guardian", "Guardian",
            "The Economist", "Economist", "Al Jazeera", "AFP",
        ]
        for src in sources:
            if src.lower() in text.lower():
                return src
        return None

    def _extract_summary(self, element) -> str | None:
        """Extract article summary/description."""
        for sel in ["p", "[class*=desc]", "[class*=summary]", "[class*=excerpt]"]:
            p = element.find(sel)
            if p:
                text = p.get_text(strip=True)
                if len(text) > 20:
                    return text
        return None

    def _extract_date(self, element) -> datetime | None:
        """Extract published date."""
        for attr in ["datetime", "data-date", "data-datetime"]:
            val = element.get(attr)
            if val:
                try:
                    return datetime.fromisoformat(val)
                except (ValueError, TypeError):
                    pass

        for el in element.find_all(["time", "span", "small"]):
            text = el.get_text(strip=True)
            for fmt in [
                "%Y-%m-%d",
                "%B %d, %Y",
                "%b %d, %Y",
                "%d %B %Y",
                "%Y/%m/%d",
            ]:
                try:
                    return datetime.strptime(text, fmt)
                except (ValueError, TypeError):
                    continue
        return None

    def _parse_api_data(self, data) -> list[NewsArticle]:
        """Parse JSON data from intercepted API response.

        Handles various possible JSON structures since we don't know
        the exact API shape yet.
        """
        articles = []

        # Try common API response shapes
        candidates = []
        if isinstance(data, dict):
            candidates = (
                data.get("articles")
                or data.get("news")
                or data.get("results")
                or data.get("data")
                or data.get("items")
                or [data]
            )
        elif isinstance(data, list):
            candidates = data

        if not candidates:
            return []

        for item in candidates:
            if not isinstance(item, dict):
                continue

            title = (
                item.get("title")
                or item.get("headline")
                or item.get("headline")
            )
            if not title:
                continue

            score = float(item.get("score") or item.get("significance") or 0)

            articles.append(
                NewsArticle(
                    title=title,
                    url=item.get("url") or item.get("link") or "",
                    source=item.get("source") or item.get("publisher"),
                    significance_score=min(score, 10.0),
                    summary=(
                        item.get("summary")
                        or item.get("description")
                        or item.get("excerpt")
                    ),
                    published_date=(
                        self._parse_date(
                            item.get("date")
                            or item.get("publishedAt")
                            or item.get("published_date")
                            or item.get("datetime")
                        )
                    ),
                )
            )

        return articles

    def _parse_date(self, date_str: str | None) -> datetime | None:
        if not date_str:
            return None
        for fmt in [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
            "%B %d, %Y",
            "%b %d, %Y",
        ]:
            try:
                return datetime.strptime(date_str, fmt)
            except (ValueError, TypeError):
                continue
        return None
