"""Ingest pipeline — converts RawJob → Company + Job DB records.

This is the glue layer between scrapers and the database.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import structlog
from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dedup.engine import compute_fingerprint, is_duplicate, mark_seen
from app.models.company import Company
from app.models.job import Job
from app.models.source import Source
from app.scrapers.base import RawJob

logger = structlog.get_logger(__name__)


def _matches_keywords(title: str, description: str | None, keywords: list[str], excluded: list[str]) -> bool:
    # Match against title only — description matching causes too many false positives
    text = title.lower()
    if any(kw.lower() in text for kw in excluded):
        return False
    return any(kw.lower() in text for kw in keywords)


def _matches_location(location_raw: str | None, target_locations: list[str]) -> bool:
    if not location_raw:
        return False
    loc = location_raw.lower()
    return any(target.lower() in loc for target in target_locations)


async def _get_or_create_company(session: AsyncSession, company_name: str) -> Company:
    slug = slugify(company_name)
    result = await session.execute(select(Company).where(Company.slug == slug))
    company = result.scalar_one_or_none()
    if company is None:
        company = Company(name=company_name, slug=slug)
        session.add(company)
        await session.flush()
    return company


async def _get_or_create_source(session: AsyncSession, source_name: str, source_type: str) -> Source:
    result = await session.execute(select(Source).where(Source.name == source_name))
    source = result.scalar_one_or_none()
    if source is None:
        source = Source(name=source_name, source_type=source_type)
        session.add(source)
        await session.flush()
    return source


async def ingest_raw_job(
    raw: RawJob,
    session: AsyncSession,
    source_name: str,
    source_type: str,
    profile: dict[str, Any],
) -> tuple[Job | None, bool]:
    """Persist a RawJob to the database.

    Returns (job, created) — created=False means it was a duplicate.
    """
    fingerprint = compute_fingerprint(raw.title, raw.company_name, raw.location_raw)

    # Fast dedup
    if await is_duplicate(fingerprint, session):
        # Update last_seen_at for existing job
        result = await session.execute(select(Job).where(Job.fingerprint == fingerprint))
        existing = result.scalar_one_or_none()
        if existing:
            existing.last_seen_at = datetime.now(timezone.utc)
            existing.is_active = True
        return existing, False

    # Get or create company + source
    company = await _get_or_create_company(session, raw.company_name)
    source = await _get_or_create_source(session, source_name, source_type)

    # Determine description text (strip HTML)
    description_text: str | None = None
    if raw.description_html:
        from bs4 import BeautifulSoup
        description_text = BeautifulSoup(raw.description_html, "lxml").get_text(separator=" ", strip=True)[:10000]

    # Profile-based relevance flags
    keywords = profile.get("keywords", [])
    excluded_keywords = profile.get("excluded_keywords", [])
    target_locations = profile.get("locations", [])

    matches_kw = _matches_keywords(raw.title, description_text, keywords, excluded_keywords)
    matches_loc = _matches_location(raw.location_raw, target_locations) or raw.remote_ok

    job = Job(
        company_id=company.id,
        source_id=source.id,
        title=raw.title[:500] if raw.title else raw.title,
        url=raw.url,
        apply_url=raw.apply_url,
        description_html=raw.description_html,
        description_text=description_text,
        location_raw=raw.location_raw[:500] if raw.location_raw else raw.location_raw,
        remote_ok=raw.remote_ok,
        external_id=raw.external_id,
        fingerprint=fingerprint,
        matches_keywords=matches_kw,
        matches_location=matches_loc,
        salary_min=raw.salary_min,
        salary_max=raw.salary_max,
        salary_currency=raw.salary_currency,
    )
    session.add(job)
    await session.flush()
    await mark_seen(fingerprint)

    logger.info(
        "Ingested job",
        title=raw.title,
        company=raw.company_name,
        location=raw.location_raw,
        matches_kw=matches_kw,
        matches_loc=matches_loc,
    )

    # Score relevance asynchronously (fire-and-forget, non-blocking)
    try:
        from app.enrichment.relevance import score_jobs
        scores = await score_jobs([(job.id, raw.title, raw.company_name)])
        if scores.get(job.id) is not None:
            job.relevance_score = scores[job.id]
    except Exception as exc:
        logger.warning("Relevance scoring failed", error=str(exc))

    return job, True
