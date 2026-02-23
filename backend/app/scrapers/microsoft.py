"""Microsoft Careers scraper.

Endpoint: https://gcsservices.careers.microsoft.com/search/api/v1/search
Tier 1 — httpx.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://gcsservices.careers.microsoft.com/search/api/v1/search"
_JOB_BASE = "https://careers.microsoft.com/us/en/job"

_LOCATION_FILTERS = [
    "Seattle,Washington,United States",
    "Redmond,Washington,United States",
    "Vancouver,British Columbia,Canada",
    "Bangalore,Karnataka,India",
    "Hyderabad,Telangana,India",
    "Chennai,Tamil Nadu,India",
]


@register
class MicrosoftScraper(BaseScraper):
    SOURCE_NAME = "microsoft"
    SOURCE_TYPE = "microsoft"
    SCRAPE_INTERVAL_MINUTES = 60

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        seen_ids: set[str] = set()

        for location in _LOCATION_FILTERS:
            skip = 0
            top = 20
            while True:
                params = {
                    "q": "software engineer",
                    "l": location,
                    "pg": skip // top + 1,
                    "pgSz": top,
                    "o": "Recent",
                    "flt": True,
                }
                try:
                    resp = await self.http.get(_SEARCH_URL, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Microsoft fetch failed", location=location, error=str(exc))
                    break

                jobs = data.get("operationResult", {}).get("result", {}).get("jobs", [])
                if not jobs:
                    break

                for job in jobs:
                    job_id = str(job.get("jobId", ""))
                    if not job_id or job_id in seen_ids:
                        continue
                    seen_ids.add(job_id)
                    yield self._parse(job)

                if len(jobs) < top:
                    break
                skip += top
                await self._jitter(1, 2)

            await self._jitter(2, 4)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("jobId", ""))
        title = job.get("title", "")
        location = job.get("primaryAddressCity") or job.get("location", "")
        url = f"{_JOB_BASE}/{job_id}" if job_id else ""

        return RawJob(
            external_id=job_id,
            title=title,
            company_name="Microsoft",
            url=url,
            apply_url=url,
            description_html=job.get("description"),
            location_raw=location,
            remote_ok="remote" in (location or "").lower(),
            raw_data=job,
        )
