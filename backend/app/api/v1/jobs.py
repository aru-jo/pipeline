"""Jobs API endpoints."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.application import UserApplication
from app.models.job import Job
from app.schemas.job import JobDetail, JobListItem, JobListResponse

router = APIRouter()


@router.get("", response_model=JobListResponse)
async def list_jobs(
    db: Annotated[AsyncSession, Depends(get_db)],
    # Filters
    location: list[str] | None = Query(default=None),
    source: list[str] | None = Query(default=None),
    active_only: bool = Query(default=True),
    matches_keywords: bool | None = Query(default=None),
    matches_location: bool | None = Query(default=None),
    min_score: int | None = Query(default=None, ge=0, le=100, description="Minimum AI relevance score (0-100)"),
    q: str | None = Query(default=None, max_length=200, description="Full-text search over title + company name"),
    since_days: int | None = Query(default=None, ge=1, le=365, description="Jobs seen in last N days"),
    # Pagination + sort
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    sort_by: str = Query(default="newest", pattern="^(newest|score)$"),
) -> JobListResponse:
    from app.models.company import Company
    from app.models.source import Source

    stmt = (
        select(Job)
        .join(Company, Job.company_id == Company.id)
        .join(Source, Job.source_id == Source.id)
        .options(selectinload(Job.company), selectinload(Job.application))
    )

    # Filters
    if active_only:
        stmt = stmt.where(Job.is_active.is_(True))
    if location:
        from sqlalchemy import or_
        stmt = stmt.where(or_(*[Job.location_raw.ilike(f"%{loc}%") for loc in location]))
    if source:
        stmt = stmt.where(Source.source_type.in_(source))
    if matches_keywords is not None:
        stmt = stmt.where(Job.matches_keywords.is_(matches_keywords))
    if matches_location is not None:
        stmt = stmt.where(Job.matches_location.is_(matches_location))
    if min_score is not None:
        stmt = stmt.where(Job.relevance_score >= min_score)
    if q:
        stmt = stmt.where(
            func.lower(Job.title).contains(q.lower())
            | func.lower(Company.name).contains(q.lower())
        )
    if since_days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=since_days)
        stmt = stmt.where(Job.first_seen_at >= cutoff)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    # Sort
    if sort_by == "score":
        stmt = stmt.order_by(Job.relevance_score.desc().nullslast(), Job.first_seen_at.desc())
    else:
        stmt = stmt.order_by(Job.first_seen_at.desc())

    # Paginate
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    jobs = (await db.execute(stmt)).scalars().all()

    items = []
    for job in jobs:
        item = JobListItem.model_validate(job)
        item.source_name = job.source.name if job.source else ""
        if job.application:
            item.application_status = job.application.status
        items.append(item)

    return JobListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{job_id}", response_model=JobDetail)
async def get_job(
    job_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> JobDetail:
    from fastapi import HTTPException
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Job)
        .where(Job.id == job_id)
        .options(selectinload(Job.company), selectinload(Job.source), selectinload(Job.application))
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    detail = JobDetail.model_validate(job)
    detail.source_name = job.source.name if job.source else ""
    if job.application:
        detail.application_status = job.application.status
    return detail
