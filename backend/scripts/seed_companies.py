"""Seed the database with companies and sources from profile.yaml.

Usage: python -m scripts.seed_companies
"""

from __future__ import annotations

import asyncio
import sys

from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_profile
from app.database import AsyncSessionLocal
from app.models.company import Company
from app.models.source import Source, SourceType


async def seed_companies(session: AsyncSession, profile: dict) -> int:
    count = 0
    companies = profile.get("companies", [])

    for entry in companies:
        name = entry.get("name", "")
        if not name:
            continue

        slug = slugify(name)
        existing = (
            await session.execute(select(Company).where(Company.slug == slug))
        ).scalar_one_or_none()

        if existing:
            # Update tokens/flags in case they changed in YAML
            existing.greenhouse_board_token = entry.get("greenhouse_token")
            existing.lever_team = entry.get("lever_team")
            existing.workday_subdomain = entry.get("workday_subdomain")
            existing.domain = entry.get("domain")
            existing.has_india_offices = entry.get("has_india_offices", False)
            existing.has_canada_offices = entry.get("has_canada_offices", False)
        else:
            company = Company(
                name=name,
                slug=slug,
                domain=entry.get("domain"),
                greenhouse_board_token=entry.get("greenhouse_token"),
                lever_team=entry.get("lever_team"),
                workday_subdomain=entry.get("workday_subdomain"),
                has_india_offices=entry.get("has_india_offices", False),
                has_canada_offices=entry.get("has_canada_offices", False),
            )
            session.add(company)
            count += 1

    return count


async def seed_sources(session: AsyncSession, profile: dict) -> int:
    sources_cfg = profile.get("sources", {})
    count = 0

    source_defaults = {
        "greenhouse": 30,
        "lever": 30,
        "amazon": 60,
        "google": 60,
        "microsoft": 60,
        "meta": 60,
        "workday": 120,
        "linkedin": 240,
        "naukri": 240,
        "instahyre": 240,
    }

    for source_type, default_interval in source_defaults.items():
        existing = (
            await session.execute(select(Source).where(Source.source_type == source_type))
        ).scalar_one_or_none()

        cfg = sources_cfg.get(source_type, {})
        enabled = cfg.get("enabled", source_type not in ("linkedin", "naukri", "instahyre"))
        interval = cfg.get("interval_minutes", default_interval)

        if existing:
            existing.is_enabled = enabled
            existing.scrape_interval_minutes = interval
        else:
            session.add(Source(
                name=source_type,
                source_type=source_type,
                is_enabled=enabled,
                scrape_interval_minutes=interval,
            ))
            count += 1

    return count


async def main() -> None:
    profile = get_profile()
    if not profile:
        print("ERROR: Could not load profile. Make sure config/profile.yaml exists.")
        sys.exit(1)

    async with AsyncSessionLocal() as session:
        companies_added = await seed_companies(session, profile)
        sources_added = await seed_sources(session, profile)
        await session.commit()

    print(f"Seeded {companies_added} new companies, {sources_added} new sources.")
    print(f"Total companies in profile: {len(profile.get('companies', []))}")


if __name__ == "__main__":
    asyncio.run(main())
