"""Sources API — health status, manual scrape trigger."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.source import Source
from app.schemas.source import SourceRead, SourceUpdate

router = APIRouter()


@router.get("", response_model=list[SourceRead])
async def list_sources(db: Annotated[AsyncSession, Depends(get_db)]) -> list[SourceRead]:
    result = await db.execute(select(Source).order_by(Source.name))
    return [SourceRead.model_validate(s) for s in result.scalars().all()]


@router.patch("/{source_id}", response_model=SourceRead)
async def update_source(
    source_id: int,
    payload: SourceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SourceRead:
    result = await db.execute(select(Source).where(Source.id == source_id))
    source = result.scalar_one_or_none()
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")

    if payload.is_enabled is not None:
        source.is_enabled = payload.is_enabled
    if payload.scrape_interval_minutes is not None:
        source.scrape_interval_minutes = payload.scrape_interval_minutes

    await db.commit()
    await db.refresh(source)
    return SourceRead.model_validate(source)


@router.post("/{source_id}/run", status_code=202)
async def trigger_run(
    source_id: int,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(select(Source).where(Source.id == source_id))
    source = result.scalar_one_or_none()
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")

    from app.scheduler.tasks import run_source_by_name
    background_tasks.add_task(run_source_by_name, source.source_type)

    return {"message": f"Scrape triggered for {source.name}", "source_id": source_id}


@router.get("/stats/summary")
async def stats_summary(db: Annotated[AsyncSession, Depends(get_db)]) -> dict:
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import func

    from app.models.job import Job

    total_jobs = (await db.execute(select(func.count(Job.id)))).scalar_one()
    active_jobs = (await db.execute(select(func.count(Job.id)).where(Job.is_active.is_(True)))).scalar_one()

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    jobs_today = (
        await db.execute(select(func.count(Job.id)).where(Job.first_seen_at >= today))
    ).scalar_one()

    from app.models.company import Company as CompanyModel
    total_companies = (
        await db.execute(select(func.count()).select_from(CompanyModel))
    ).scalar_one()

    return {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "jobs_added_today": jobs_today,
        "total_companies": total_companies,
    }
