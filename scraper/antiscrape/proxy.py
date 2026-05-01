from loguru import logger


class ProxyManager:
    """Manages proxy rotation for scraping."""

    def __init__(self, enabled: bool = False, proxy_url: str | None = None):
        self.enabled = enabled
        self.proxy_url = proxy_url
        self._current_index = 0

    def get_playwright_proxy(self) -> dict | None:
        if not self.enabled or not self.proxy_url:
            return None
        return {"server": self.proxy_url}

    @property
    def is_enabled(self) -> bool:
        return self.enabled and bool(self.proxy_url)

    def rotate(self) -> None:
        """Rotate to next proxy. Currently supports single proxy."""
        logger.debug("Proxy rotation requested (single proxy configured)")
