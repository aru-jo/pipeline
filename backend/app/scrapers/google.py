"""Google Careers scraper.

Endpoint: https://careers.google.com/api/jobs/search/
Tier 1 — httpx.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://careers.google.com/api/jobs/search/"
_JOB_BASE = "https://careers.google.com/jobs/results"

_LOCATION_FILTERS = [
    "Seattle, WA, USA",
    "Kirkland, WA, USA",
    "Redmond, WA, USA",
    "Vancouver, BC, Canada",
    "Bangalore, Karnataka, India",
    "Hyderabad, Telangana, India",
]


@register
class GoogleScraper(BaseScraper):
    SOURCE_NAME = "google"
    SOURCE_TYPE = "google"
    SCRAPE_INTERVAL_MINUTES = 60

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        seen_ids: set[str] = set()

        for location in _LOCATION_FILTERS:
            page_token = None
            while True:
                params: dict[str, Any] = {
                    "q": "software engineer",
                    "location": location,
                    "employment_type": "FULL_TIME",
                }
                if page_token:
                    params["page_token"] = page_token

                try:
                    resp = await self.http.get(_SEARCH_URL, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Google fetch failed", location=location, error=str(exc))
                    break

                for job in data.get("jobs", []):
                    job_id = str(job.get("job_id", ""))
                    if not job_id or job_id in seen_ids:
                        continue
                    seen_ids.add(job_id)
                    yield self._parse(job)

                page_token = data.get("next_page_token")
                if not page_token:
                    break
                await self._jitter(1, 2)

            await self._jitter(2, 4)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("job_id", ""))
        title = job.get("title", "")
        locations = job.get("locations", [])
        location_raw = ", ".join(locations) if locations else None
        url = f"{_JOB_BASE}/{job_id}" if job_id else ""

        return RawJob(
            external_id=job_id,
            title=title,
            company_name="Google",
            url=url,
            apply_url=url,
            description_html=job.get("description"),
            location_raw=location_raw,
            remote_ok=job.get("has_remote", False),
            raw_data=job,
        )
