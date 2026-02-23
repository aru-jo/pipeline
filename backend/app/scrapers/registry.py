"""Scraper auto-discovery registry.

Drop a .py file in the scrapers/ directory that subclasses BaseScraper and
defines SOURCE_NAME — the registry will find it automatically.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from app.scrapers.base import BaseScraper

logger = structlog.get_logger(__name__)

_registry: dict[str, type["BaseScraper"]] = {}


def _discover() -> None:
    """Import every module in the scrapers package to trigger registration."""
    import app.scrapers as pkg

    for _finder, module_name, _ispkg in pkgutil.iter_modules(pkg.__path__):
        if module_name in ("base", "registry"):
            continue
        full_name = f"app.scrapers.{module_name}"
        try:
            importlib.import_module(full_name)
        except Exception:
            logger.exception("Failed to import scraper module", module=full_name)


def register(cls: type["BaseScraper"]) -> type["BaseScraper"]:
    """Class decorator — called automatically by BaseScraper subclasses."""
    name = getattr(cls, "SOURCE_NAME", None)
    if name:
        _registry[name] = cls
        logger.debug("Registered scraper", name=name)
    return cls


def get_scraper(name: str) -> type["BaseScraper"] | None:
    if not _registry:
        _discover()
    return _registry.get(name)


def all_scrapers() -> dict[str, type["BaseScraper"]]:
    if not _registry:
        _discover()
    return dict(_registry)
