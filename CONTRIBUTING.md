# Contributing to Job Search Aggregator

## Adding a New Scraper

The scraper plugin system is designed to make adding new sources as easy as possible.

### Steps

1. **Create** `backend/app/scrapers/mysource.py`
2. **Implement** the `BaseScraper` interface
3. **Register** with `@register` decorator
4. **Add** to `config/profile.example.yaml`
5. **Test** with `make scrape SOURCE=mysource`

### Template

```python
"""My Source scraper — brief description."""

from __future__ import annotations
from collections.abc import AsyncGenerator
from typing import Any

import structlog
from app.scrapers.base import BaseScraper, RawJob
from app.scrapers.registry import register

logger = structlog.get_logger(__name__)

@register
class MySourceScraper(BaseScraper):
    SOURCE_NAME = "mysource"      # unique, lowercase
    SOURCE_TYPE = "custom"        # or add to SourceType enum
    SCRAPE_INTERVAL_MINUTES = 60
    REQUIRES_BROWSER = False       # True if using Playwright

    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        resp = await self.http.get("https://api.mysource.com/jobs")
        resp.raise_for_status()

        for job in resp.json().get("jobs", []):
            yield RawJob(
                external_id=str(job["id"]),    # unique within source
                title=job["title"],
                company_name=job["company"],
                url=job["url"],
                apply_url=job.get("apply_url"),
                description_html=job.get("description"),
                location_raw=job.get("location"),
                remote_ok=job.get("is_remote", False),
                # Optional salary fields
                salary_min=job.get("salary_min"),
                salary_max=job.get("salary_max"),
                salary_currency=job.get("currency"),
            )

        await self._jitter(1, 3)  # be polite
```

### Rules

- `SOURCE_NAME` must be globally unique across all scrapers
- The `RawJob.external_id` must be stable — it's used for dedup alongside title/company/location
- Call `self._jitter()` between requests (1-3s for Tier 1, 3-8s for Tier 2/3)
- Log failures with `logger.warning(...)` and `continue` — don't raise
- Never store credentials; only use public/unauthenticated endpoints
- If using Playwright, set `REQUIRES_BROWSER = True`

### Dedup note

The fingerprint is `SHA256(normalized_title | normalized_company | normalized_location)`. Your `external_id` is a secondary key — the fingerprint is what prevents duplicate DB records across sources.

## Running Tests

```bash
make test
```

Tests use pytest + pytest-asyncio. Mock HTTP responses with `pytest-httpx`.

## Code Style

- `ruff` for linting and formatting: `make lint` and `make format`
- Type annotations required on all public functions
- Keep scrapers focused — parsing only; business logic belongs in `ingest.py`
