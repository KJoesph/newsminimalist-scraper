from datetime import datetime
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from loguru import logger

from config.settings import settings
from scraper.parsers.schemas import NewsArticle


class NewsletterParser:
    """Parse articles from the newsletter archive.

    The newsletter (newsletter.newsminimalist.com) contains archived
    daily digests that can serve as an alternative data source.
    """

    def __init__(self):
        self.client = httpx.Client(
            headers={"User-Agent": settings.USER_AGENT},
            follow_redirects=True,
            timeout=15,
        )

    def fetch_latest(self) -> list[NewsArticle]:
        """Fetch the latest newsletter issue."""
        url = settings.NEWSLETTER_URL
        logger.info(f"Fetching newsletter from {url}")
        try:
            resp = self.client.get(url)
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"Newsletter fetch failed: {e}")
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        return self._parse_newsletter(soup)

    def _parse_newsletter(self, soup: BeautifulSoup) -> list[NewsArticle]:
        """Extract articles from a newsletter page."""
        articles = []
        seen = set()

        # Newsletters typically structure articles with links and descriptions
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            title = link.get_text(strip=True)

            if not title or len(title) < 10:
                continue
            if title in seen:
                continue

            # Skip navigation links
            if href.startswith("#") or href == "/":
                continue

            full_url = urljoin(settings.NEWSLETTER_URL, href)
            if full_url in seen:
                continue

            seen.add(title)
            seen.add(full_url)

            summary = ""
            parent = link.parent
            if parent:
                p = parent.find_next_sibling(["p", "div"])
                if p:
                    summary = p.get_text(strip=True)[:300]

            # Try to find a significance score in the text
            score = self._extract_score(link, parent)

            articles.append(
                NewsArticle(
                    title=title,
                    url=full_url,
                    significance_score=score,
                    summary=summary or None,
                    source="Newsletter",
                )
            )

        logger.info(f"Newsletter: found {len(articles)} articles")
        return articles

    def _extract_score(self, link, parent) -> float:
        """Extract significance score from surrounding text."""
        import re

        texts = []
        if parent:
            texts.append(parent.get_text())
        if link.parent:
            texts.append(link.parent.get_text())

        for text in texts:
            m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10", text)
            if m:
                return min(float(m.group(1)), 10.0)
        return 0.0

    def close(self):
        self.client.close()
