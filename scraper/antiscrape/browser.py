import json
import asyncio
from pathlib import Path

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page,
)
from loguru import logger

from config.settings import settings
from scraper.antiscrape.headers import random_user_agent, random_viewport
from scraper.antiscrape.proxy import ProxyManager


class BrowserManager:
    """Manage Playwright browser lifecycle with anti-detection measures."""

    def __init__(self, proxy_manager: ProxyManager | None = None):
        self.proxy_manager = proxy_manager or ProxyManager(
            enabled=settings.PROXY_ENABLED,
            proxy_url=settings.PROXY_URL,
        )
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, *args):
        await self.stop()

    async def start(self) -> None:
        """Launch browser with stealth-friendly configuration."""
        self._playwright = await async_playwright().start()
        width, height = random_viewport()

        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-setuid-sandbox",
            "--disable-infobars",
            f"--window-size={width},{height}",
        ]

        proxy_config = self.proxy_manager.get_playwright_proxy()

        self._browser = await self._playwright.chromium.launch(
            headless=settings.HEADLESS,
            args=launch_args,
            proxy=proxy_config,
            channel="chrome",
        )

        self._context = await self._browser.new_context(
            user_agent=random_user_agent(),
            viewport={"width": width, "height": height},
            locale="en-US",
            timezone_id="America/New_York",
            permissions=["geolocation"],
            ignore_https_errors=True,
        )

        # Override webdriver detection
        await self._context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
        """)

        await self._load_cookies()
        logger.info("Browser started successfully")

    async def stop(self) -> None:
        """Clean up browser resources."""
        if self._context:
            await self._save_cookies()
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Browser stopped")

    async def new_page(self) -> Page:
        """Create a new page with timeout configured."""
        page = await self._context.new_page()
        page.set_default_timeout(settings.PAGE_LOAD_TIMEOUT)
        return page

    async def safe_goto(self, page: Page, url: str) -> bool:
        """Navigate to URL with retry logic. Returns True on success."""
        for attempt in range(settings.MAX_RETRIES):
            try:
                response = await page.goto(url, wait_until="domcontentloaded")
                if response and response.status == 429:
                    delay = settings.RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        f"Rate limited (429), retrying in {delay}s "
                        f"(attempt {attempt + 1}/{settings.MAX_RETRIES})"
                    )
                    await asyncio.sleep(delay)
                    continue
                # Check if we hit Vercel Security Checkpoint
                if "Vercel Security Checkpoint" in await page.title():
                    logger.warning("Vercel WAF challenge detected")
                    if attempt < settings.MAX_RETRIES - 1:
                        delay = settings.RETRY_BASE_DELAY * (2 ** attempt)
                        await asyncio.sleep(delay)
                        continue
                    return False
                await page.wait_for_load_state("networkidle")
                return True
            except Exception as e:
                logger.error(f"Navigation failed: {e}")
                if attempt < settings.MAX_RETRIES - 1:
                    await asyncio.sleep(settings.RETRY_BASE_DELAY * (2 ** attempt))
                    continue
                return False
        return False

    def _cookie_path(self) -> Path:
        return Path(settings.COOKIE_FILE)

    async def _save_cookies(self) -> None:
        """Persist cookies to disk for reuse."""
        if not self._context:
            return
        cookies = await self._context.cookies()
        self._cookie_path().write_text(json.dumps(cookies, indent=2))

    async def _load_cookies(self) -> None:
        """Load previously saved cookies."""
        path = self._cookie_path()
        if not path.exists() or not self._context:
            return
        try:
            cookies = json.loads(path.read_text())
            await self._context.add_cookies(cookies)
            logger.debug(f"Loaded {len(cookies)} cookies from {path}")
        except Exception as e:
            logger.warning(f"Failed to load cookies: {e}")
