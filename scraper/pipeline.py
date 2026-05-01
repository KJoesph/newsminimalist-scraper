from loguru import logger
from rich.console import Console
from rich.table import Table

from scraper.parsers.schemas import ScrapeResult, NewsArticle
from scraper.storage.file_output import FileOutput
from scraper.storage.database import Database


class Pipeline:
    """Process scraped articles through the output pipeline.

    Supports real-time (per-article) and batch (per-session) output.
    """

    def __init__(self):
        self.file_output = FileOutput()
        self.database = Database()
        self.console = Console()

    def process(self, result: ScrapeResult) -> None:
        """Run full pipeline on a scrape result."""
        if not result.articles:
            logger.warning("No articles to process")
            return

        # 1. Print to console (real-time)
        self._print_table(result.articles)

        # 2. Database
        self.database.init()
        inserted = self.database.save_articles(result)

        # 3. File output
        self.file_output.save(result)

        logger.success(
            f"Pipeline complete: {inserted} new / "
            f"{len(result.articles)} total articles"
        )

    def stream_article(self, article: NewsArticle) -> None:
        """Process a single article (for real-time streaming)."""
        self.file_output.append_json(article.model_dump(mode="json"))

    def _print_table(self, articles: list[NewsArticle]) -> None:
        """Display articles as a rich table in terminal."""
        table = Table(title=f"News Minimalist — {len(articles)} Articles")

        table.add_column("Score", style="cyan", no_wrap=True)
        table.add_column("Title", style="white")
        table.add_column("Source", style="green")
        table.add_column("Summary", style="dim", max_width=60)

        for article in sorted(
            articles, key=lambda a: a.significance_score, reverse=True
        ):
            score_str = f"{article.significance_score:.1f}"
            title = article.title[:80]
            source = article.source or "—"
            summary = (article.summary or "")[:100]

            # Color-code scores
            score_style = "red" if article.significance_score >= 8 else (
                "yellow" if article.significance_score >= 6 else "green"
            )
            table.add_row(
                f"[{score_style}]{score_str}[/{score_style}]",
                title,
                source,
                summary,
            )

        self.console.print(table)
