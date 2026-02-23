"""CLI for manual operations: python -m app.cli <command> [args]

Commands:
  scrape [source|all]   Run scrapers
  reindex               Re-evaluate matches_keywords for all jobs using current profile
  score [--force]       Score job relevance via Claude Haiku (requires ANTHROPIC_API_KEY).
                        By default only scores jobs where relevance_score IS NULL.
                        Pass --force to re-score all jobs.
"""

from __future__ import annotations

import asyncio
import os
import sys


async def _run_scrape(source: str) -> None:
    from app.scheduler.tasks import run_source_by_name
    from app.scrapers.registry import all_scrapers

    if source == "all":
        for name in all_scrapers():
            print(f"==> Scraping {name}...")
            await run_source_by_name(name)
    else:
        print(f"==> Scraping {source}...")
        await run_source_by_name(source)



async def _run_reindex() -> None:
    """Re-evaluate matches_keywords for all jobs using current profile keywords."""
    from sqlalchemy import select, update

    from app.config import get_profile
    from app.database import AsyncSessionLocal
    from app.models.job import Job
    from app.scrapers.ingest import _matches_keywords

    profile = get_profile()
    keywords = profile.get("keywords", [])
    excluded = profile.get("excluded_keywords", [])

    print(f"==> Reindexing with {len(keywords)} keywords...")

    updated = 0
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Job.id, Job.title))
        rows = result.all()

        batch = []
        for job_id, title in rows:
            new_val = _matches_keywords(title, None, keywords, excluded)
            batch.append({"b_id": job_id, "b_kw": new_val})

        # Bulk update in one shot
        if batch:
            for row in batch:
                await session.execute(
                    update(Job).where(Job.id == row["b_id"]).values(matches_keywords=row["b_kw"])
                )
            await session.commit()
            updated = len(batch)

    # Count new matches
    async with AsyncSessionLocal() as session:
        from sqlalchemy import func
        total_match = (await session.execute(
            select(func.count()).where(Job.matches_keywords.is_(True))
        )).scalar_one()

    print(f"==> Reindexed {updated} jobs. {total_match} now match keywords.")


async def _run_score(force: bool = False) -> None:
    """Score job relevance via Claude Haiku and persist to DB.

    Args:
        force: If True, re-score all jobs regardless of existing scores.
               If False (default), only score jobs where relevance_score IS NULL.
    """
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("WARNING: ANTHROPIC_API_KEY is not set — skipping relevance scoring.")
        print("Set ANTHROPIC_API_KEY in your environment and try again.")
        return

    from sqlalchemy import select, update

    from app.database import AsyncSessionLocal
    from app.enrichment.relevance import score_jobs
    from app.models.job import Job

    mode = "all jobs" if force else "unscored jobs (relevance_score IS NULL)"
    print(f"==> Scoring relevance for {mode}...")

    async with AsyncSessionLocal() as session:
        stmt = select(Job.id, Job.title, Job.company_id)
        if not force:
            stmt = stmt.where(Job.relevance_score.is_(None))
        result = await session.execute(stmt)
        rows = result.all()

    if not rows:
        print("==> No jobs to score.")
        return

    # We need company names — fetch them
    from app.models.company import Company

    async with AsyncSessionLocal() as session:
        company_ids = list({row.company_id for row in rows})
        comp_result = await session.execute(
            select(Company.id, Company.name).where(Company.id.in_(company_ids))
        )
        company_map: dict[int, str] = {cid: name for cid, name in comp_result.all()}

    # Build (job_id, title, company_name) tuples
    job_tuples: list[tuple[int, str, str]] = [
        (row.id, row.title, company_map.get(row.company_id, ""))
        for row in rows
    ]

    total = len(job_tuples)
    print(f"==> {total} jobs to score, in batches of 50...")

    scored = 0
    committed = 0
    batch_size = 50
    commit_every = 200

    async with AsyncSessionLocal() as session:
        for batch_start in range(0, total, batch_size):
            batch = job_tuples[batch_start : batch_start + batch_size]

            scores = await score_jobs(batch)

            for job_id, _title, _company in batch:
                if job_id in scores:
                    await session.execute(
                        update(Job)
                        .where(Job.id == job_id)
                        .values(relevance_score=scores[job_id])
                    )
                    scored += 1

            committed_in_session = batch_start + len(batch)
            # Commit every 200 jobs (or at the end)
            if committed_in_session - committed >= commit_every or committed_in_session >= total:
                await session.commit()
                committed = committed_in_session
                print(f"    Scored and committed {min(committed_in_session, total)}/{total} jobs...")

    print(f"==> Done. Scored {scored}/{total} jobs.")


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    cmd = args[0]
    if cmd == "scrape":
        source = args[1] if len(args) > 1 else "all"
        asyncio.run(_run_scrape(source))
    elif cmd == "reindex":
        asyncio.run(_run_reindex())
    elif cmd == "score":
        force = "--force" in args[1:]
        asyncio.run(_run_score(force=force))
    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
