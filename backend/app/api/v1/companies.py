"""Companies API endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.company import Company
from app.models.job import Job
from app.schemas.company import CompanyRead

router = APIRouter()


@router.get("", response_model=list[CompanyRead])
async def list_companies(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str | None = Query(default=None),
    sort_by: str = Query(default="name", pattern="^(name|open_jobs)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> list[CompanyRead]:
    # Subquery: count of relevant (matches_keywords) active jobs per company
    open_jobs_sq = (
        select(Job.company_id, func.count(Job.id).label("open_jobs_count"))
        .where(Job.is_active.is_(True), Job.matches_keywords.is_(True))
        .group_by(Job.company_id)
        .subquery()
    )

    stmt = select(Company, func.coalesce(open_jobs_sq.c.open_jobs_count, 0).label("open_jobs_count")).outerjoin(
        open_jobs_sq, Company.id == open_jobs_sq.c.company_id
    )

    if q:
        stmt = stmt.where(func.lower(Company.name).contains(q.lower()))

    stmt = stmt.order_by(open_jobs_sq.c.open_jobs_count.desc().nullslast(), Company.name)

    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).all()

    result = []
    for company, open_jobs_count in rows:
        item = CompanyRead.model_validate(company)
        item.open_jobs_count = open_jobs_count or 0
        result.append(item)
    return result


@router.get("/{company_id}", response_model=CompanyRead)
async def get_company(
    company_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CompanyRead:
    from fastapi import HTTPException

    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return CompanyRead.model_validate(company)
