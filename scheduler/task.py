import asyncio
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from scraper.engine import ScrapingEngine


def start_scheduler(interval_seconds: int = 86400) -> AsyncIOScheduler:
    """Start periodic scraping job."""
    scheduler = AsyncIOScheduler()

    async def job():
        logger.info(f"Scheduled scrape triggered at {datetime.now()}")
        engine = ScrapingEngine()
        await engine.run_once()

    scheduler.add_job(job, "interval", seconds=interval_seconds)
    scheduler.start()

    logger.info(
        f"Scheduler started: every {interval_seconds}s "
        f"({interval_seconds / 3600:.1f} hours)"
    )
    return scheduler


async def run_scheduled(interval_seconds: int = 86400) -> None:
    """Run the scheduler loop."""
    scheduler = start_scheduler(interval_seconds)

    # Run the first job immediately
    engine = ScrapingEngine()
    await engine.run_once()

    try:
        # Keep running
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Scheduler stopped by user")
        scheduler.shutdown()
