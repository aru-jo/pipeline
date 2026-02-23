"""Deduplication engine.

Fingerprint = SHA-256 of normalized(title) | normalized(company) | normalized(location)

WARNING: The fingerprint algorithm must NEVER change after the first run.
Changing it invalidates all existing dedup records and will cause re-ingestion
of every job in the database.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.redis_client import get_redis

logger = structlog.get_logger(__name__)

# Redis key prefix and TTL for the fingerprint cache
_REDIS_PREFIX = "dedup:fp:"
_REDIS_TTL = 60 * 60 * 24 * 7  # 7 days — bloom-filter-like cache


def _normalize(text: str | None) -> str:
    """Lowercase, strip accents, remove non-alphanumeric, collapse whitespace."""
    if not text:
        return ""
    # Unicode normalize
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    # Remove everything except letters, digits, spaces
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_fingerprint(title: str, company: str, location: str | None) -> str:
    """Return hex SHA-256 of the canonical job identifier string.

    Algorithm is intentionally simple and stable.
    """
    parts = [_normalize(title), _normalize(company), _normalize(location)]
    canonical = "|".join(parts)
    return hashlib.sha256(canonical.encode()).hexdigest()


async def is_duplicate(fingerprint: str, session: AsyncSession) -> bool:
    """Return True if the fingerprint already exists.

    Uses Redis as fast first-check; falls back to DB as authoritative source.
    """
    redis = get_redis()
    key = f"{_REDIS_PREFIX}{fingerprint}"

    # Fast path: Redis
    if await redis.exists(key):
        return True

    # Slow path: DB
    from app.models.job import Job
    result = await session.execute(select(Job.id).where(Job.fingerprint == fingerprint).limit(1))
    if result.scalar_one_or_none() is not None:
        # Warm the cache
        await redis.setex(key, _REDIS_TTL, "1")
        return True

    return False


async def mark_seen(fingerprint: str) -> None:
    """Write fingerprint to Redis cache after successful DB insert."""
    redis = get_redis()
    key = f"{_REDIS_PREFIX}{fingerprint}"
    await redis.setex(key, _REDIS_TTL, "1")
