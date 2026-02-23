"""Amazon Jobs scraper.

Endpoint: https://www.amazon.jobs/en/search.json
Tier 1 — httpx, public endpoint.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://www.amazon.jobs/en/search.json"
_JOB_BASE = "https://www.amazon.jobs"

# Location codes for target markets
_LOCATION_QUERIES = [
    "Seattle, Washington, USA",
    "Redmond, Washington, USA",
    "Bellevue, Washington, USA",
    "Vancouver, British Columbia, CAN",
    "Bengaluru, Karnataka, IND",
    "Hyderabad, Telangana, IND",
    "Chennai, Tamil Nadu, IND",
]


@register
class AmazonScraper(BaseScraper):
    SOURCE_NAME = "amazon"
    SOURCE_TYPE = "amazon"
    SCRAPE_INTERVAL_MINUTES = 60

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from app.config import get_profile

        profile = get_profile()
        keywords = profile.get("keywords", ["software engineer"])

        seen_ids: set[str] = set()

        for location in _LOCATION_QUERIES:
            for keyword in keywords[:3]:  # Limit to top 3 keywords to avoid rate limits
                page = 0
                while True:
                    params = {
                        "base_query": keyword,
                        "loc_query": location,
                        "job_type": "Full-Time",
                        "category[]": "software-development",
                        "offset": page * 10,
                        "result_limit": 10,
                        "sort": "recent",
                    }
                    try:
                        resp = await self.http.get(_SEARCH_URL, params=params)
                        resp.raise_for_status()
                        data = resp.json()
                    except Exception as exc:
                        logger.warning("Amazon fetch failed", location=location, error=str(exc))
                        break

                    jobs: list[dict[str, Any]] = data.get("jobs", [])
                    if not jobs:
                        break

                    for job in jobs:
                        job_id = str(job.get("id_icims", job.get("id", "")))
                        if job_id in seen_ids:
                            continue
                        seen_ids.add(job_id)
                        yield self._parse(job)

                    if len(jobs) < 10:
                        break
                    page += 1
                    await self._jitter(1, 3)

            await self._jitter(2, 5)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("id_icims", job.get("id", "")))
        title = job.get("title", "")
        location = job.get("location", "")
        url_path = job.get("job_path", "")
        url = f"{_JOB_BASE}{url_path}" if url_path else ""

        return RawJob(
            external_id=job_id,
            title=title,
            company_name="Amazon",
            url=url,
            apply_url=url,
            description_html=job.get("description"),
            location_raw=location,
            remote_ok=job.get("is_remote", False),
            raw_data=job,
        )
