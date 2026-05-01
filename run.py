#!/usr/bin/env python3
"""News Minimalist Scraper — Entry Point.

Usage:
    python run.py                    # Single scrape
    python run.py --schedule         # Run on a schedule
    python run.py --interval 3600    # Custom interval (seconds)
    python run.py --output json      # Override output mode
    python run.py --no-headless      # Visible browser for debugging
"""

import argparse
import asyncio
import sys

from config.settings import settings
from monitor.logger import setup_logging
from scraper.engine import ScrapingEngine
from scheduler.task import run_scheduled


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape newsminimalist.com — AI-ranked news aggregator"
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run on a recurring schedule instead of once",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=settings.SCRAPE_INTERVAL,
        help=f"Schedule interval in seconds (default: {settings.SCRAPE_INTERVAL})",
    )
    parser.add_argument(
        "--output",
        choices=["json", "csv", "db", "all", "screen"],
        help="Override output mode",
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser in visible mode (for debugging)",
    )
    parser.add_argument(
        "--log-level",
        choices=["TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR"],
        default=settings.LOG_LEVEL,
        help="Logging verbosity",
    )
    return parser.parse_args()


async def main():
    args = parse_args()

    # Apply overrides
    if args.output:
        settings.OUTPUT_MODE = args.output
    if args.no_headless:
        settings.HEADLESS = False

    setup_logging(log_level=args.log_level)

    if args.schedule:
        await run_scheduled(interval_seconds=args.interval)
    else:
        engine = ScrapingEngine()
        result = await engine.run_once()
        if result.article_count == 0:
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
