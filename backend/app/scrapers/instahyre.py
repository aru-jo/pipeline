"""Instahyre scraper — India startups, Tier 3.

Public search API, no auth required.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://www.instahyre.com/api/v1/opportunity/"
_JOB_BASE = "https://www.instahyre.com/job"


@register
class InstahyreScraper(BaseScraper):
    SOURCE_NAME = "instahyre"
    SOURCE_TYPE = "instahyre"
    SCRAPE_INTERVAL_MINUTES = 240

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from app.config import get_profile

        profile = get_profile()
        keywords = profile.get("keywords", ["software engineer"])

        seen_ids: set[str] = set()
        page = 1

        for keyword in keywords[:2]:
            while page <= 5:
                params = {
                    "q": keyword,
                    "page": page,
                    "location": "Bengaluru,Hyderabad,Chennai",
                    "experience": "2-8",
                }
                try:
                    resp = await self.http.get(_SEARCH_URL, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Instahyre fetch failed", error=str(exc))
                    break

                results = data.get("results", [])
                if not results:
                    break

                for job in results:
                    job_id = str(job.get("id", ""))
                    if not job_id or job_id in seen_ids:
                        continue
                    seen_ids.add(job_id)
                    yield self._parse(job)

                if not data.get("next"):
                    break
                page += 1
                await self._jitter(2, 5)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("id", ""))
        title = job.get("designation", "")
        company = job.get("company", {}).get("name", "Unknown")
        location = job.get("location", "")
        url = f"{_JOB_BASE}/{job_id}"

        return RawJob(
            external_id=job_id,
            title=title,
            company_name=company,
            url=url,
            apply_url=url,
            description_html=job.get("description"),
            location_raw=location,
            remote_ok=job.get("is_remote", False),
            raw_data=job,
        )
