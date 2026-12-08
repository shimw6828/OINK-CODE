from fastapi import APIRouter

from app.api.routes import health, jobs, sequences

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(sequences.router, prefix="/sequences", tags=["sequences"])
router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
