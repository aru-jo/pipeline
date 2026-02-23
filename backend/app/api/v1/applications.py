"""Applications (manual tracking) API endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.application import ApplicationEvent, ApplicationStatus, UserApplication
from app.schemas.application import ApplicationCreate, ApplicationRead, ApplicationUpdate

router = APIRouter()


def _enrich(app: UserApplication) -> ApplicationRead:
    item = ApplicationRead.model_validate(app)
    if app.job:
        item.job_title = app.job.title
        item.company_name = app.job.company.name if app.job.company else ""
    return item


@router.get("", response_model=list[ApplicationRead])
async def list_applications(
    db: Annotated[AsyncSession, Depends(get_db)],
    status: list[str] | None = None,
) -> list[ApplicationRead]:
    from app.models.job import Job
    from app.models.company import Company
    stmt = (
        select(UserApplication)
        .options(
            selectinload(UserApplication.events),
            selectinload(UserApplication.job).selectinload(Job.company),
        )
    )
    if status:
        stmt = stmt.where(UserApplication.status.in_(status))
    stmt = stmt.order_by(UserApplication.updated_at.desc())
    result = await db.execute(stmt)
    return [_enrich(app) for app in result.scalars().all()]


@router.post("", response_model=ApplicationRead, status_code=201)
async def create_application(
    payload: ApplicationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationRead:
    from app.models.job import Job

    # Verify job exists
    job = (await db.execute(select(Job).where(Job.id == payload.job_id))).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check for duplicate
    existing = (
        await db.execute(select(UserApplication).where(UserApplication.job_id == payload.job_id))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Application already tracked for this job")

    app = UserApplication(job_id=payload.job_id, status=payload.status, notes=payload.notes)
    db.add(app)

    event = ApplicationEvent(to_status=payload.status, note="Tracking started")
    app.events = [event]

    await db.commit()
    result = await db.execute(
        select(UserApplication)
        .where(UserApplication.id == app.id)
        .options(selectinload(UserApplication.events))
    )
    app = result.scalar_one()
    return ApplicationRead.model_validate(app)


@router.patch("/{app_id}", response_model=ApplicationRead)
async def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationRead:
    result = await db.execute(
        select(UserApplication)
        .where(UserApplication.id == app_id)
        .options(selectinload(UserApplication.events))
    )
    app = result.scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=404, detail="Application not found")

    old_status = app.status

    if payload.status is not None and payload.status != app.status:
        app.status = payload.status
        event = ApplicationEvent(
            application_id=app.id,
            from_status=old_status,
            to_status=payload.status,
        )
        db.add(event)

    if payload.notes is not None:
        app.notes = payload.notes
    if payload.resume_version is not None:
        app.resume_version = payload.resume_version
    if payload.applied_at is not None:
        app.applied_at = payload.applied_at

    await db.commit()
    result = await db.execute(
        select(UserApplication)
        .where(UserApplication.id == app.id)
        .options(selectinload(UserApplication.events))
    )
    app = result.scalar_one()
    return ApplicationRead.model_validate(app)


@router.delete("/{app_id}", status_code=204)
async def delete_application(
    app_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    result = await db.execute(select(UserApplication).where(UserApplication.id == app_id))
    app = result.scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=404, detail="Application not found")
    await db.delete(app)
    await db.commit()
