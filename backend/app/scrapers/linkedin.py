"""LinkedIn scraper — unauthenticated, Tier 3.

Disabled by default.  Uses public job search without login.
Rate-limited to once per 4 hours, off-peak only.
"""

from __future__ import annotations

import random
from collections.abc import AsyncGenerator
from typing import Any

import structlog
from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

_SEARCH_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

_LOCATION_QUERIES = [
    ("Seattle, WA", "United States"),
    ("Vancouver, BC", "Canada"),
    # India — major tech hubs
    ("Bengaluru", "India"),
    ("Hyderabad", "India"),
    ("Chennai", "India"),
    ("Pune", "India"),
    ("Gurgaon", "India"),
    ("Noida", "India"),
    ("Mumbai", "India"),
    ("Delhi", "India"),
]

_KEYWORDS = ["software engineer", "senior software engineer", "backend engineer"]


@register
class LinkedInScraper(BaseScraper):
    SOURCE_NAME = "linkedin"
    SOURCE_TYPE = "linkedin"
    REQUIRES_BROWSER = False  # Uses httpx for public guest API
    SCRAPE_INTERVAL_MINUTES = 240

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        seen_ids: set[str] = set()

        for keyword in _KEYWORDS[:2]:
            for location, country in _LOCATION_QUERIES:
                start = 0
                while start < 200:  # LinkedIn guest API caps at ~200 results per query
                    params = {
                        "keywords": keyword,
                        "location": f"{location}, {country}",
                        "start": start,
                        "count": 25,
                        "f_TPR": "r604800",  # last 7 days
                    }
                    try:
                        resp = await self.http.get(_SEARCH_URL, params=params)
                        resp.raise_for_status()
                        soup = BeautifulSoup(resp.text, "lxml")
                    except Exception as exc:
                        logger.warning("LinkedIn fetch failed", location=location, error=str(exc))
                        break

                    job_cards = soup.find_all("div", class_="base-card")
                    if not job_cards:
                        break

                    for card in job_cards:
                        raw = self._parse_card(card)
                        if raw and raw.external_id not in seen_ids:
                            seen_ids.add(raw.external_id)
                            yield raw

                    if len(job_cards) < 25:
                        break
                    start += 25
                    await self._jitter(3, 8)

                await self._jitter(5, 12)

    def _parse_card(self, card: Any) -> RawJob | None:
        try:
            link = card.find("a", class_="base-card__full-link")
            url = link["href"].split("?")[0] if link else ""
            job_id = card.get("data-entity-urn", "").split(":")[-1]
            title_el = card.find("h3", class_="base-search-card__title")
            title = title_el.get_text(strip=True) if title_el else ""
            company_el = card.find("h4", class_="base-search-card__subtitle")
            company = company_el.get_text(strip=True) if company_el else "Unknown"
            location_el = card.find("span", class_="job-search-card__location")
            location = location_el.get_text(strip=True) if location_el else None

            if not job_id or not title:
                return None

            return RawJob(
                external_id=job_id,
                title=title,
                company_name=company,
                url=url,
                apply_url=url,
                description_html=None,
                location_raw=location,
                remote_ok="remote" in (location or "").lower(),
            )
        except Exception:
            return None
