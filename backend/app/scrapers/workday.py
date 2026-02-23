"""Workday generalized scraper using Playwright.

Tier 2 — one scraper handles all Workday-based companies.

Config fields per company:
  workday_subdomain  (required) e.g. "salesforce"
  workday_domain     (optional, default "wd1") e.g. "wd5"
  workday_site       (optional, default "External") e.g. "Salesforce"
"""

from __future__ import annotations

import random
from collections.abc import AsyncGenerator
from typing import Any

import structlog

from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)


@register
class WorkdayScraper(BaseScraper):
    SOURCE_NAME = "workday"
    SOURCE_TYPE = "workday"
    REQUIRES_BROWSER = True
    SCRAPE_INTERVAL_MINUTES = 120

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        from playwright.async_api import async_playwright

        from app.config import get_profile

        profile = get_profile()
        companies = [c for c in profile.get("companies", []) if c.get("workday_subdomain")]

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)

            for company in companies:
                subdomain = company["workday_subdomain"]
                company_name = company["name"]
                workday_domain = company.get("workday_domain", "wd1")
                workday_site = company.get("workday_site", "External")

                try:
                    async for job in self._scrape_company(
                        browser, subdomain, company_name, workday_domain, workday_site
                    ):
                        yield job
                except Exception as exc:
                    logger.warning("Workday scrape failed", company=company_name, error=str(exc))

                await self._jitter(3, 8)

            await browser.close()

    async def _scrape_company(
        self,
        browser: Any,
        subdomain: str,
        company_name: str,
        workday_domain: str,
        workday_site: str,
    ) -> AsyncGenerator[RawJob, None]:
        context = await browser.new_context(
            viewport={"width": random.randint(1280, 1920), "height": random.randint(800, 1080)},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/12{random.randint(0, 4)}.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        captured: list[dict] = []
        base_url = f"https://{subdomain}.{workday_domain}.myworkdayjobs.com/{workday_site}"

        # Intercept the XHR that Workday fires on page load — works regardless of site path.
        async def on_response(response: Any) -> None:
            if "/wday/cxs/" in response.url and response.request.method == "POST":
                try:
                    body = await response.json()
                    jobs = body.get("jobPostings", [])
                    if jobs:
                        captured.extend(jobs)
                except Exception:
                    pass

        page.on("response", on_response)

        try:
            await page.goto(base_url, wait_until="networkidle", timeout=30000)
            await self._jitter(2, 4)

            logger.info("Workday fetched", company=company_name, count=len(captured))
            for job in captured:
                yield self._parse(job, company_name, base_url)

        except Exception as exc:
            logger.warning("Workday page error", company=company_name, error=str(exc))
        finally:
            await context.close()

    def _parse(self, job: dict[str, Any], company_name: str, base_url: str) -> RawJob:
        title = job.get("title", "")
        location = job.get("locationsText", "")
        job_path = job.get("externalPath", "")
        url = f"{base_url}{job_path}" if job_path else base_url
        external_id = job.get("bulletFields", [job_path])[0] if job.get("bulletFields") else job_path

        return RawJob(
            external_id=external_id or job_path,
            title=title,
            company_name=company_name,
            url=url,
            apply_url=url,
            description_html=None,
            location_raw=location,
            remote_ok="remote" in (location or "").lower(),
            raw_data=job,
        )
