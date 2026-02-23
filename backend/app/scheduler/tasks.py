"""Scheduler tasks — each function is called by APScheduler."""

from __future__ import annotations

import structlog

logger = structlog.get_logger(__name__)


async def run_source_by_name(source_type: str) -> None:
    """Run a scraper by its source type name and ingest results."""
    from datetime import datetime, timezone

    from app.config import get_profile
    from app.database import AsyncSessionLocal
    from app.models.source import RunStatus, Source
    from app.notifications.sse_publisher import publish_scrape_complete
    from app.scrapers.ingest import ingest_raw_job
    from app.scrapers.registry import get_scraper
    from sqlalchemy import select

    scraper_cls = get_scraper(source_type)
    if scraper_cls is None:
        logger.warning("No scraper registered", source_type=source_type)
        return

    profile = get_profile()
    jobs_found = 0
    errors = 0

    async with AsyncSessionLocal() as session:
        # Mark source as running
        source_result = await session.execute(select(Source).where(Source.source_type == source_type))
        source = source_result.scalar_one_or_none()
        if source:
            source.last_run_status = RunStatus.RUNNING
            await session.commit()

    try:
        async with scraper_cls() as scraper:
            async for raw_job in scraper.fetch_jobs():
                async with AsyncSessionLocal() as session:
                    try:
                        job, created = await ingest_raw_job(
                            raw_job, session, source_type, source_type, profile
                        )
                        if created and job:
                            jobs_found += 1
                            # Publish SSE notification for new matching jobs
                            if job.matches_keywords or job.matches_location:
                                from app.notifications.sse_publisher import publish_new_job
                                await publish_new_job(
                                    job.id, job.title,
                                    raw_job.company_name, raw_job.location_raw
                                )
                        await session.commit()
                    except Exception as exc:
                        await session.rollback()
                        logger.warning("Ingest failed for job", title=raw_job.title, error=str(exc))
                        errors += 1

    except Exception as exc:
        logger.error("Scraper failed", source_type=source_type, error=str(exc))
        async with AsyncSessionLocal() as session:
            source_result = await session.execute(select(Source).where(Source.source_type == source_type))
            source = source_result.scalar_one_or_none()
            if source:
                source.last_run_status = RunStatus.ERROR
                source.last_error_message = str(exc)
                source.consecutive_failures += 1
                source.last_run_at = datetime.now(timezone.utc)
            await session.commit()
        return

    # Mark success
    async with AsyncSessionLocal() as session:
        source_result = await session.execute(select(Source).where(Source.source_type == source_type))
        source = source_result.scalar_one_or_none()
        if source:
            source.last_run_status = RunStatus.OK if errors == 0 else RunStatus.ERROR
            source.last_run_jobs_found = jobs_found
            source.last_run_at = datetime.now(timezone.utc)
            source.consecutive_failures = 0
            source.last_error_message = None
        await session.commit()

    await publish_scrape_complete(source_type, jobs_found)
    logger.info("Scrape complete", source_type=source_type, jobs_found=jobs_found, errors=errors)


