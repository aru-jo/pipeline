"""Lever public API scraper.

Endpoint: https://api.lever.co/v0/postings/{team}?mode=json
No authentication required.  Tier 1 — zero Playwright.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_BASE = "https://api.lever.co/v0/postings"


@register
class LeverScraper(BaseScraper):
    SOURCE_NAME = "lever"
    SOURCE_TYPE = "lever"
    SCRAPE_INTERVAL_MINUTES = 30

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from app.config import get_profile

        profile = get_profile()
        companies = profile.get("companies", [])

        for company in companies:
            team = company.get("lever_team")
            if not team:
                continue

            company_name = company["name"]
            url = f"{_BASE}/{team}?mode=json"

            try:
                resp = await self.http.get(url)
                resp.raise_for_status()
                jobs: list[dict[str, Any]] = resp.json()
            except Exception as exc:
                logger.warning("Lever fetch failed", company=company_name, error=str(exc))
                await self._jitter(2, 5)
                continue

            logger.info("Lever fetched", company=company_name, count=len(jobs))

            for job in jobs:
                yield self._parse(job, company_name)

            await self._jitter(1, 3)

    def _parse(self, job: dict[str, Any], company_name: str) -> RawJob:
        job_id = job.get("id", "")
        title = job.get("text", "")
        location = job.get("categories", {}).get("location")
        commitment = job.get("categories", {}).get("commitment", "")
        url = job.get("hostedUrl", "")
        apply_url = job.get("applyUrl", url)

        # Description
        description_html = None
        if "description" in job:
            description_html = job["description"]
        elif "descriptionPlain" in job:
            description_html = f"<pre>{job['descriptionPlain']}</pre>"

        remote_ok = "remote" in (location or "").lower() or "remote" in commitment.lower()

        return RawJob(
            external_id=str(job_id),
            title=title,
            company_name=company_name,
            url=url,
            apply_url=apply_url,
            description_html=description_html,
            location_raw=location,
            remote_ok=remote_ok,
            raw_data=job,
        )
