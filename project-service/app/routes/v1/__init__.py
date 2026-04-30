from fastapi import APIRouter

from app.routes.v1.projects import router as projects_router

router = APIRouter(prefix="/v1")

router.include_router(projects_router)
