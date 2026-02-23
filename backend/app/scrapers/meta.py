"""Meta Careers scraper via GraphQL.

Endpoint: https://www.metacareers.com/graphql
Tier 1 — httpx.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_GRAPHQL_URL = "https://www.metacareers.com/graphql"
_JOB_BASE = "https://www.metacareers.com/jobs"

_LOCATIONS = ["Seattle", "Bellevue", "Vancouver", "Bengaluru", "Hyderabad", "Chennai"]


@register
class MetaScraper(BaseScraper):
    SOURCE_NAME = "meta"
    SOURCE_TYPE = "meta"
    SCRAPE_INTERVAL_MINUTES = 60

    _QUERY = """
    query JobSearchQuery($search_input: JobSearchInput!) {
      job_search(search_input: $search_input) {
        results {
          id
          title
          sub_title
          apply_url
          location {
            city
            state
            country
          }
          teams
          is_remote
          job_description_text
          post_date
        }
        page_info {
          total_count
          end_cursor
          has_next_page
        }
      }
    }
    """

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        seen_ids: set[str] = set()

        for location in _LOCATIONS:
            cursor = None
            while True:
                variables: dict[str, Any] = {
                    "search_input": {
                        "q": "software engineer",
                        "location": location,
                        "teams": [],
                        "is_remote": False,
                        "sort_by_new": True,
                        "page_size": 25,
                    }
                }
                if cursor:
                    variables["search_input"]["after"] = cursor

                try:
                    resp = await self.http.post(
                        _GRAPHQL_URL,
                        json={"query": self._QUERY, "variables": variables},
                        headers={"Content-Type": "application/json"},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Meta fetch failed", location=location, error=str(exc))
                    break

                search = data.get("data", {}).get("job_search", {})
                results = search.get("results", [])

                for job in results:
                    job_id = str(job.get("id", ""))
                    if not job_id or job_id in seen_ids:
                        continue
                    seen_ids.add(job_id)
                    yield self._parse(job)

                page_info = search.get("page_info", {})
                if not page_info.get("has_next_page"):
                    break
                cursor = page_info.get("end_cursor")
                await self._jitter(1, 3)

            await self._jitter(2, 4)

    def _parse(self, job: dict[str, Any]) -> RawJob:
        job_id = str(job.get("id", ""))
        title = job.get("title", "")
        location_obj = job.get("location", {})
        city = location_obj.get("city", "")
        state = location_obj.get("state", "")
        country = location_obj.get("country", "")
        location_raw = ", ".join(filter(None, [city, state, country]))
        url = f"{_JOB_BASE}/{job_id}"
        apply_url = job.get("apply_url", url)

        return RawJob(
            external_id=job_id,
            title=title,
            company_name="Meta",
            url=url,
            apply_url=apply_url,
            description_html=job.get("job_description_text"),
            location_raw=location_raw,
            remote_ok=job.get("is_remote", False),
            raw_data=job,
        )
