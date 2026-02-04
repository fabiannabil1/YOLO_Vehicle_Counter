from fastapi import APIRouter

from app.api.v1.routes.jobs import router as jobs_router
from app.api.v1.routes.rules import router as rules_router
from app.api.v1.routes.sources import router as sources_router
from app.api.v1.routes.stats import router as stats_router

api_router = APIRouter()
api_router.include_router(sources_router, prefix="/sources", tags=["sources"])
api_router.include_router(rules_router, prefix="/rules", tags=["rules"])
api_router.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
api_router.include_router(stats_router, prefix="/stats", tags=["stats"])
