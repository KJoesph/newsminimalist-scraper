import sqlite3
from pathlib import Path

from loguru import logger

from config.settings import settings
from scraper.parsers.schemas import NewsArticle, ScrapeResult


class Database:
    """SQLite persistence for scraped articles."""

    def __init__(self):
        self.db_path = settings.output_path / "news.db"

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        """Create tables if they don't exist."""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT,
                    source TEXT,
                    significance_score REAL DEFAULT 0,
                    summary TEXT,
                    published_date TEXT,
                    scraped_at TEXT NOT NULL,
                    UNIQUE(title, url)
                );
                CREATE INDEX IF NOT EXISTS idx_articles_score
                    ON articles(significance_score DESC);
                CREATE INDEX IF NOT EXISTS idx_articles_date
                    ON articles(published_date);
            """)
        logger.debug(f"Database initialized at {self.db_path}")

    def save_articles(self, result: ScrapeResult) -> int:
        """Insert articles, skipping duplicates. Returns count inserted."""
        count = 0
        with self._connect() as conn:
            for article in result.articles:
                try:
                    conn.execute(
                        """INSERT OR IGNORE INTO articles
                        (title, url, source, significance_score,
                         summary, published_date, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (
                            article.title,
                            article.url,
                            article.source,
                            article.significance_score,
                            article.summary,
                            (
                                article.published_date.isoformat()
                                if article.published_date
                                else None
                            ),
                            article.scraped_at.isoformat(),
                        ),
                    )
                    count += 1
                except Exception as e:
                    logger.warning(f"DB insert failed for '{article.title[:50]}': {e}")
            conn.commit()

        logger.info(
            f"Database: inserted {count} new articles "
            f"({len(result.articles) - count} duplicates skipped)"
        )
        return count

    def get_top_articles(self, limit: int = 20) -> list[NewsArticle]:
        """Get highest-scoring articles."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM articles ORDER BY significance_score DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [NewsArticle(**dict(r)) for r in rows]

    def article_count(self) -> int:
        with self._connect() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM articles"
            ).fetchone()[0]
