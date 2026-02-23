"""Apple Jobs scraper.

Endpoint: https://jobs.apple.com/api/role/search
Tier 1 — httpx (no browser required).

Searches across target locations with pagination.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://jobs.apple.com/api/role/search"
_JOB_BASE = "https://jobs.apple.com/en-us/details"

# Location slugs recognised by the Apple Jobs API
_LOCATIONS = [
    "seattle-wa-united-states",
    "bellevue-wa-united-states",
    "kirkland-wa-united-states",
    "vancouver-british-columbia-canada",
    "bangalore-karnataka-india",
    "hyderabad-telangana-india",
]


@register
class AppleScraper(BaseScraper):
    SOURCE_NAME = "apple"
    SOURCE_TYPE = "apple"
    SCRAPE_INTERVAL_MINUTES = 60

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        seen_ids: set[str] = set()

        for location in _LOCATIONS:
            page = 1
            while True:
                params: dict[str, Any] = {
                    "q": "software engineer",
                    "location": location,
                    "page": page,
                    "sort": "newest",
                }

                try:
                    resp = await self.http.get(_SEARCH_URL, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Apple fetch failed", location=location, page=page, error=str(exc))
                    break

                results: list[dict[str, Any]] = data.get("searchResults", [])
                if not results:
                    break

                logger.info("Apple fetched", location=location, page=page, count=len(results))

                for job in results:
                    job_id = str(job.get("positionId", ""))
                    if not job_id or job_id in seen_ids:
                        continue
                    seen_ids.add(job_id)
                    yield self._parse(job)

                total = data.get("totalRecords", 0)
                if page * 20 >= total:
                    break
                page += 1
                await self._jitter(1, 2)

            await self._jitter(2, 4)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("positionId", ""))
        title = job.get("postingTitle", "")

        locations = job.get("locations", [])
        if locations:
            location_raw = ", ".join(
                loc.get("name", "") if isinstance(loc, dict) else str(loc)
                for loc in locations
            )
        else:
            location_raw = None

        # Apple job URLs follow: /en-us/details/{positionId}/{slug}
        job_path = job.get("jobUrl", f"/en-us/details/{job_id}")
        if job_path.startswith("http"):
            url = job_path
        else:
            url = f"https://jobs.apple.com{job_path}"

        return RawJob(
            external_id=job_id,
            title=title,
            company_name="Apple",
            url=url,
            apply_url=url,
            description_html=job.get("description"),
            location_raw=location_raw[:500] if location_raw else None,
            remote_ok="remote" in (location_raw or "").lower(),
            raw_data=job,
        )
