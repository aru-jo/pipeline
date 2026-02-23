"""APScheduler initialization — called from FastAPI lifespan."""

from __future__ import annotations

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = structlog.get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


def setup_scheduler(profile: dict) -> AsyncIOScheduler:
    """Configure and return the scheduler based on profile YAML."""
    from app.scheduler.tasks import run_source_by_name

    scheduler = get_scheduler()
    sources_cfg = profile.get("sources", {})

    _add_source_job(scheduler, sources_cfg, "greenhouse", run_source_by_name, default_minutes=30)
    _add_source_job(scheduler, sources_cfg, "lever", run_source_by_name, default_minutes=30)
    _add_source_job(scheduler, sources_cfg, "amazon", run_source_by_name, default_minutes=60)
    _add_source_job(scheduler, sources_cfg, "google", run_source_by_name, default_minutes=60)
    _add_source_job(scheduler, sources_cfg, "microsoft", run_source_by_name, default_minutes=60)
    _add_source_job(scheduler, sources_cfg, "meta", run_source_by_name, default_minutes=60)
    _add_source_job(scheduler, sources_cfg, "workday", run_source_by_name, default_minutes=120)
    _add_source_job(scheduler, sources_cfg, "ashby", run_source_by_name, default_minutes=30)
    _add_source_job(scheduler, sources_cfg, "apple", run_source_by_name, default_minutes=60)
    _add_source_job(scheduler, sources_cfg, "linkedin", run_source_by_name, default_minutes=240)
    _add_source_job(scheduler, sources_cfg, "naukri", run_source_by_name, default_minutes=240)
    _add_source_job(scheduler, sources_cfg, "instahyre", run_source_by_name, default_minutes=240)

    logger.info("Scheduler configured", jobs=len(scheduler.get_jobs()))
    return scheduler


def _add_source_job(
    scheduler: AsyncIOScheduler,
    sources_cfg: dict,
    source_name: str,
    run_fn,
    default_minutes: int,
) -> None:
    cfg = sources_cfg.get(source_name, {})
    enabled = cfg.get("enabled", True)
    if not enabled:
        logger.info("Source disabled, skipping scheduler", source=source_name)
        return

    minutes = cfg.get("interval_minutes", default_minutes)
    scheduler.add_job(
        run_fn,
        trigger=IntervalTrigger(minutes=minutes),
        args=[source_name],
        id=f"scrape_{source_name}",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Scheduled source", source=source_name, interval_minutes=minutes)
