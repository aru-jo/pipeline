"""Greenhouse public API scraper.

Endpoint: https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
No authentication required.  Tier 1 — zero Playwright.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_BASE = "https://boards-api.greenhouse.io/v1/boards"


@register
class GreenhouseScraper(BaseScraper):
    SOURCE_NAME = "greenhouse"
    SOURCE_TYPE = "greenhouse"
    SCRAPE_INTERVAL_MINUTES = 30

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        """Iterate over all configured Greenhouse companies and yield jobs."""
        from app.config import get_profile

        profile = get_profile()
        companies = profile.get("companies", [])

        for company in companies:
            token = company.get("greenhouse_token")
            if not token:
                continue

            company_name = company["name"]
            url = f"{_BASE}/{token}/jobs?content=true"

            try:
                resp = await self.http.get(url)
                resp.raise_for_status()
                data = resp.json()
            except Exception as exc:
                logger.warning("Greenhouse fetch failed", company=company_name, error=str(exc))
                await self._jitter(2, 5)
                continue

            jobs: list[dict[str, Any]] = data.get("jobs", [])
            logger.info("Greenhouse fetched", company=company_name, count=len(jobs))

            for job in jobs:
                yield self._parse(job, company_name)

            await self._jitter(1, 3)

    def _parse(self, job: dict[str, Any], company_name: str) -> RawJob:
        job_id = str(job.get("id", ""))
        title = job.get("title", "")
        location = job.get("location", {}).get("name") if isinstance(job.get("location"), dict) else None
        url = job.get("absolute_url", "")

        # Extract description from content
        description_html = None
        if "content" in job and job["content"]:
            description_html = job["content"]

        return RawJob(
            external_id=job_id,
            title=title,
            company_name=company_name,
            url=url,
            apply_url=url,  # Greenhouse apply links are the listing URL
            description_html=description_html,
            location_raw=location,
            remote_ok="remote" in (location or "").lower(),
            raw_data=job,
        )
