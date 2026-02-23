"""Base scraper contract — stable plugin interface."""

from __future__ import annotations

import asyncio
import random
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Any

import httpx
import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)


@dataclass
class RawJob:
    """Normalized job record returned by all scrapers."""

    external_id: str
    title: str
    company_name: str
    url: str
    apply_url: str | None
    description_html: str | None
    location_raw: str | None
    remote_ok: bool

    # Optional enrichment
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None

    # Extra scraper-specific data preserved for debugging
    raw_data: dict[str, Any] = field(default_factory=dict)


class BaseScraper(ABC):
    """All scrapers inherit from this.  Adding a new source = one new file."""

    # Subclasses must define these
    SOURCE_NAME: str  # unique name e.g. "greenhouse"
    SOURCE_TYPE: str  # matches SourceType enum value
    REQUIRES_BROWSER: bool = False
    SCRAPE_INTERVAL_MINUTES: int = 60

    def __init__(self, company_config: dict[str, Any] | None = None) -> None:
        self.company_config = company_config or {}
        self._settings = get_settings()
        self._http: httpx.AsyncClient | None = None

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    @property
    def http(self) -> httpx.AsyncClient:
        if self._http is None or self._http.is_closed:
            self._http = httpx.AsyncClient(
                timeout=self._settings.scrape_request_timeout,
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/124.0.0.0 Safari/537.36"
                    )
                },
            )
        return self._http

    async def close(self) -> None:
        if self._http and not self._http.is_closed:
            await self._http.aclose()

    async def _jitter(self, min_s: float = 1.0, max_s: float = 3.0) -> None:
        """Random delay to be a polite scraper."""
        await asyncio.sleep(random.uniform(min_s, max_s))

    # ── Plugin contract ───────────────────────────────────────────────────────

    @abstractmethod
    async def fetch_jobs(self) -> AsyncGenerator[RawJob, None]:
        """Yield RawJob records.  Must be implemented by every scraper."""
        # pragma: no cover — abstract
        yield  # type: ignore[misc]

    # ── Context manager support ───────────────────────────────────────────────

    async def __aenter__(self) -> "BaseScraper":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()
