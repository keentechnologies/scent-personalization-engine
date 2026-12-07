from fastapi import APIRouter

from app.api.routes.quiz.sensitivity import router as sensitivity_router
from app.api.routes.quiz.gender import router as gender_router
from app.api.routes.quiz.perception import router as perception_router
from app.api.routes.quiz.personality import router as personality_router
from app.api.routes.quiz.occasion import router as occasion_router

quiz_router = APIRouter()
quiz_router.include_router(sensitivity_router)
quiz_router.include_router(gender_router)
quiz_router.include_router(perception_router)
quiz_router.include_router(personality_router)
quiz_router.include_router(occasion_router)

__all__ = ["quiz_router"]
