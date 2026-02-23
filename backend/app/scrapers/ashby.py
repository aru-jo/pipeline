"""Ashby ATS public API scraper.

Endpoint: https://api.ashbyhq.com/posting-api/job-board/{token}
No authentication required.  Tier 1 — zero Playwright.

Config field per company: ashby_token
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_BASE = "https://api.ashbyhq.com/posting-api/job-board"


@register
class AshbyScraper(BaseScraper):
    SOURCE_NAME = "ashby"
    SOURCE_TYPE = "ashby"
    SCRAPE_INTERVAL_MINUTES = 30

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from app.config import get_profile

        profile = get_profile()
        companies = profile.get("companies", [])

        for company in companies:
            token = company.get("ashby_token")
            if not token:
                continue

            company_name = company["name"]
            url = f"{_BASE}/{token}"

            try:
                resp = await self.http.get(url)
                resp.raise_for_status()
                data = resp.json()
            except Exception as exc:
                logger.warning("Ashby fetch failed", company=company_name, error=str(exc))
                await self._jitter(2, 5)
                continue

            jobs: list[dict[str, Any]] = data.get("jobs", [])
            logger.info("Ashby fetched", company=company_name, count=len(jobs))

            for job in jobs:
                yield self._parse(job, company_name)

            await self._jitter(1, 3)

    def _parse(self, job: dict[str, Any], company_name: str) -> RawJob:
        job_id = str(job.get("id", ""))
        title = job.get("title", "")
        location = job.get("location")  # plain string in Ashby API
        url = job.get("jobUrl", "")

        return RawJob(
            external_id=job_id,
            title=title,
            company_name=company_name,
            url=url,
            apply_url=url,
            description_html=job.get("descriptionHtml"),
            location_raw=location,
            remote_ok="remote" in (location or "").lower(),
            raw_data=job,
        )
