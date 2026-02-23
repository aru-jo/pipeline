"""SSE publisher — publishes new-job events to Redis pub/sub channel."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import structlog

from app.redis_client import get_redis

logger = structlog.get_logger(__name__)

_CHANNEL = "jobsearch:new_jobs"


async def publish_new_job(job_id: int, title: str, company_name: str, location: str | None) -> None:
    """Publish a new-job event to the Redis channel consumed by the SSE endpoint."""
    redis = get_redis()
    payload = json.dumps(
        {
            "type": "new_job",
            "job_id": job_id,
            "title": title,
            "company": company_name,
            "location": location,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
    )
    try:
        await redis.publish(_CHANNEL, payload)
    except Exception as exc:
        logger.warning("SSE publish failed", error=str(exc))


async def publish_scrape_complete(source_name: str, jobs_found: int) -> None:
    """Notify the frontend that a scrape run finished."""
    redis = get_redis()
    payload = json.dumps(
        {
            "type": "scrape_complete",
            "source": source_name,
            "jobs_found": jobs_found,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
    )
    try:
        await redis.publish(_CHANNEL, payload)
    except Exception as exc:
        logger.warning("SSE publish failed", error=str(exc))
