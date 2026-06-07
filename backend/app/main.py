from typing import List
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.api import api_router
from app.schemas.nutrition import ExtractFoodsRequest, ExtractedFoodItem
from app.services.spacy_extractor import SpacyExtractorService
from app.core.database import SessionLocal
from app.services.usda_seeder import USDASeederService
from app.api.v1.endpoints import food, nutrition, goals

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run database seeding on startup
    async with SessionLocal() as db:
        await USDASeederService.seed_database(db)
    yield

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API for parsing natural language dietary entries and tracking calories/macros",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan
)

# Set CORS middleware
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


# Root health-check endpoint
@app.get("/", tags=["health-check"])
async def root_health_check():
    """
    Standard health check endpoint indicating the service is running.
    """
    return {
        "status": "healthy",
        "app": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT
    }


@app.post("/extract-foods", response_model=List[ExtractedFoodItem], tags=["nlp"])
async def extract_foods_endpoint(payload: ExtractFoodsRequest):
    """
    Extract food names and quantities from natural language text using spaCy and regex.
    """
    extracted = SpacyExtractorService.extract_foods(payload.text)
    res = []
    for item in extracted:
        if item.unit == "count":
            qty = item.quantity
        else:
            # Recombine for legacy compatibility
            if item.unit in {"ml", "g", "oz", "l", "kg", "mg"}:
                qty = f"{item.quantity}{item.unit}"
            else:
                qty = f"{item.quantity} {item.unit}"
        res.append(ExtractedFoodItem(food=item.food, quantity=qty))
    return res



# Include combined versioned routers
app.include_router(api_router, prefix="/api/v1")

# Mount foods router directly at root to support GET /foods/search and POST /foods endpoints
app.include_router(food.router, prefix="/foods", tags=["foods"])

# Mount nutrition router directly at root to support POST /nutrition/calculate endpoint
app.include_router(nutrition.router, prefix="/nutrition", tags=["nutrition"])

# Mount goals router directly at root to support POST /goals/analyze endpoint
app.include_router(goals.router, prefix="/goals", tags=["goals"])


