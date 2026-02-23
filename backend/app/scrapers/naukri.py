"""Naukri scraper — India-primary, Tier 3.

Uses Playwright to scrape public search results.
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

_BASE_URL = "https://www.naukri.com"
_LOCATIONS = ["bengaluru", "hyderabad", "chennai"]
_KEYWORDS = ["software engineer", "backend engineer", "SDE"]


@register
class NaukriScraper(BaseScraper):
    SOURCE_NAME = "naukri"
    SOURCE_TYPE = "naukri"
    REQUIRES_BROWSER = True
    SCRAPE_INTERVAL_MINUTES = 240

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    f"Chrome/12{random.randint(0, 4)}.0.0.0 Safari/537.36"
                ),
            )
            page = await context.new_page()

            seen_ids: set[str] = set()

            for keyword in _KEYWORDS[:2]:
                for location in _LOCATIONS:
                    url = f"{_BASE_URL}/{keyword.replace(' ', '-')}-jobs-in-{location}"
                    try:
                        await page.goto(url, wait_until="networkidle", timeout=30000)
                        await self._jitter(2, 5)

                        content = await page.content()
                        soup = BeautifulSoup(content, "lxml")

                        for card in soup.find_all("article", class_="jobTuple"):
                            raw = self._parse_card(card)
                            if raw and raw.external_id not in seen_ids:
                                seen_ids.add(raw.external_id)
                                yield raw

                    except Exception as exc:
                        logger.warning("Naukri scrape failed", url=url, error=str(exc))

                    await self._jitter(4, 10)

            await browser.close()

    def _parse_card(self, card: Any) -> RawJob | None:
        try:
            link = card.find("a", class_="title")
            if not link:
                return None
            title = link.get_text(strip=True)
            url = link.get("href", "")
            job_id = card.get("data-job-id", url.split("/")[-1])

            company_el = card.find("a", class_="subTitle")
            company = company_el.get_text(strip=True) if company_el else "Unknown"

            location_el = card.find("span", class_="location")
            location = location_el.get_text(strip=True) if location_el else None

            return RawJob(
                external_id=str(job_id),
                title=title,
                company_name=company,
                url=url,
                apply_url=url,
                description_html=None,
                location_raw=location,
                remote_ok=False,
            )
        except Exception:
            return None
