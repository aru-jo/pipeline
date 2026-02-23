"""API v1 router — aggregates all sub-routers."""

from fastapi import APIRouter

from app.api.v1 import jobs, companies, applications, sources, events

router = APIRouter(prefix="/api/v1")

router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
router.include_router(companies.router, prefix="/companies", tags=["companies"])
router.include_router(applications.router, prefix="/applications", tags=["applications"])
router.include_router(sources.router, prefix="/sources", tags=["sources"])
router.include_router(events.router, prefix="/events", tags=["events"])
