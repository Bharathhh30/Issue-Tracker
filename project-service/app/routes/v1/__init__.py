from fastapi import APIRouter

from app.routes.v1.comments import router as comments_router
from app.routes.v1.issues import router as issues_router
from app.routes.v1.projects import router as projects_router

router = APIRouter(prefix="/v1")

router.include_router(projects_router)
router.include_router(issues_router)
router.include_router(comments_router)
