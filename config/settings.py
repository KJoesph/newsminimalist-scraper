from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Base URLs
    BASE_URL: str = "https://www.newsminimalist.com"
    NEWSLETTER_URL: str = "https://newsletter.newsminimalist.com"

    # Routes that bypass WAF
    DATA_ROUTE: str = "/api/news"

    # Scraping frequency (seconds)
    SCRAPE_INTERVAL: int = 86400

    # Output
    OUTPUT_MODE: str = "all"  # json / csv / db / all / screen
    OUTPUT_DIR: str = "./output"

    # Browser
    HEADLESS: bool = True
    BROWSER_TIMEOUT: int = 30000  # ms
    PAGE_LOAD_TIMEOUT: int = 30000

    # Anti-scrape
    COOKIE_FILE: str = "./cookies.json"
    USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    # Proxy
    PROXY_ENABLED: bool = False
    PROXY_URL: str | None = None

    # Retry
    MAX_RETRIES: int = 3
    RETRY_BASE_DELAY: float = 2.0  # seconds

    # Logging
    LOG_LEVEL: str = "INFO"

    @property
    def DATA_URL(self) -> str:
        return f"{self.BASE_URL}{self.DATA_ROUTE}"

    @property
    def output_path(self) -> Path:
        return Path(self.OUTPUT_DIR)


settings = Settings()
