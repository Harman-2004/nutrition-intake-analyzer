from fastapi import APIRouter
from app.api.v1.endpoints import auth, nutrition, food, goals

api_router = APIRouter()

# Include version 1 routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(nutrition.router, prefix="/nutrition", tags=["nutrition"])
api_router.include_router(food.router, prefix="/foods", tags=["foods"])
api_router.include_router(goals.router, prefix="/goals", tags=["goals"])


