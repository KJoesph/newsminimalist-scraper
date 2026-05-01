import json
from pathlib import Path

import pandas as pd
from loguru import logger

from config.settings import settings
from scraper.parsers.schemas import ScrapeResult


class FileOutput:
    """Write scraped data to JSON and CSV files."""

    def __init__(self):
        self.output_dir = settings.output_path
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save(self, result: ScrapeResult) -> dict[str, Path]:
        """Save to configured formats. Returns dict of format -> path."""
        saved = {}
        records = [a.model_dump(mode="json") for a in result.articles]
        df = pd.DataFrame(records)

        if settings.OUTPUT_MODE in ("json", "all"):
            path = self._save_json(records, result)
            saved["json"] = path

        if settings.OUTPUT_MODE in ("csv", "all"):
            path = self._save_csv(df, result)
            saved["csv"] = path

        return saved

    def _save_json(
        self, records: list[dict], result: ScrapeResult
    ) -> Path:
        path = self.output_dir / "news.json"
        output = {
            "scraped_at": result.scraped_at.isoformat(),
            "article_count": result.article_count,
            "articles": records,
        }
        path.write_text(json.dumps(output, indent=2, ensure_ascii=False))
        logger.info(f"Saved JSON ({len(records)} articles) → {path}")
        return path

    def _save_csv(self, df: pd.DataFrame, result: ScrapeResult) -> Path:
        path = self.output_dir / "news.csv"
        df.to_csv(path, index=False)
        logger.info(f"Saved CSV ({len(df)} rows) → {path}")
        return path

    def append_json(self, article_dict: dict) -> None:
        """Append a single article to the JSON lines file (real-time)."""
        path = self.output_dir / "news_stream.jsonl"
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(article_dict, ensure_ascii=False) + "\n")
