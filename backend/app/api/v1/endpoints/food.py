import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.models.nutrition import Food
from app.schemas.nutrition import FoodCreate, FoodOut, FoodMatchItem, FoodExtractRequest, FoodExtractResponse, MealTimeClassifyResponse
from app.services.fuzzy_matcher import FuzzyMatcherService
from app.services.spacy_extractor import SpacyExtractorService
from app.services.meal_time_classifier import MealTimeClassifierService

router = APIRouter()


@router.get("/search", response_model=List[FoodOut])
async def search_foods(
    q: str = Query(..., min_length=1, description="Fuzzy search term for food name"),
    limit: int = Query(10, ge=1, le=100, description="Max number of items to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: AsyncSession = Depends(get_db)
):
    """
    Search for foods in the catalog.
    Uses PostgreSQL trigram indexing and similarity ordering for efficient, fuzzy matching.
    """
    cleaned_query = q.strip()
    if not cleaned_query:
        return []

    # Query using ILIKE for broad matches and order by trigram similarity
    stmt = (
        select(Food)
        .filter(Food.food_name.ilike(f"%{cleaned_query}%"))
        .order_by(func.similarity(Food.food_name, cleaned_query).desc())
        .limit(limit)
        .offset(offset)
    )
    
    result = await db.execute(stmt)
    foods = result.scalars().all()
    return foods


@router.get("/match", response_model=List[FoodMatchItem])
async def match_foods(
    q: str = Query(..., min_length=1, description="Fuzzy query for matching foods"),
    limit: int = Query(5, ge=1, le=20, description="Max number of items to return"),
    db: AsyncSession = Depends(get_db)
):
    """
    Fuzzy match a query against the food database using RapidFuzz WRatio.
    Returns the top 5 matches with similarity scores.
    """
    return await FuzzyMatcherService.match_food(q, db, limit=limit)


@router.get("/{id}", response_model=FoodOut)
async def get_food_by_id(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve full nutrition details for a specific food using its UUID.
    """
    stmt = select(Food).filter(Food.id == id)
    result = await db.execute(stmt)
    food_item = result.scalars().first()
    
    if not food_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with ID '{id}' not found"
        )
        
    return food_item


@router.post("", response_model=FoodOut, status_code=status.HTTP_201_CREATED)
async def create_food(
    payload: FoodCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new food item in the catalog.
    Returns 400 Bad Request if a food item with the same name already exists.
    """
    # Check if name already exists to prevent integrity errors
    stmt = select(Food).filter(Food.food_name.ilike(payload.food_name.strip()))
    result = await db.execute(stmt)
    if result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Food item with name '{payload.food_name}' already exists."
        )

    db_food = Food(
        food_name=payload.food_name.strip(),
        serving_size=payload.serving_size.strip(),
        calories=payload.calories,
        protein=payload.protein,
        carbs=payload.carbs,
        fat=payload.fat,
        fiber=payload.fiber,
        sugar=payload.sugar,
        sodium=payload.sodium
    )
    
    try:
        db.add(db_food)
        await db.commit()
        await db.refresh(db_food)
        return db_food
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error. Check if the name is unique."
        )


@router.post("/bulk-import", response_model=List[FoodOut], status_code=status.HTTP_201_CREATED)
async def bulk_import_foods(
    payload: List[FoodCreate],
    db: AsyncSession = Depends(get_db)
):
    """
    Bulk import multiple food items.
    Skips items that have duplicate names with existing catalog items or items within the list.
    """
    imported_items = []
    seen_names = set()

    for item in payload:
        name_clean = item.food_name.strip()
        name_lower = name_clean.lower()
        
        # Avoid duplicate checks within the batch
        if name_lower in seen_names:
            continue
            
        # Check against database
        stmt = select(Food).filter(Food.food_name.ilike(name_clean))
        result = await db.execute(stmt)
        if result.scalars().first():
            continue
            
        seen_names.add(name_lower)
        
        db_food = Food(
            food_name=name_clean,
            serving_size=item.serving_size.strip(),
            calories=item.calories,
            protein=item.protein,
            carbs=item.carbs,
            fat=item.fat,
            fiber=item.fiber,
            sugar=item.sugar,
            sodium=item.sodium
        )
        db.add(db_food)
        imported_items.append(db_food)
        
    if imported_items:
        try:
            await db.commit()
            # Refresh all newly created objects
            for item in imported_items:
                await db.refresh(item)
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Error occurred during bulk import database operations."
            )
            
    return imported_items


@router.post("/extract", response_model=FoodExtractResponse, status_code=status.HTTP_200_OK)
async def extract_foods_from_text(payload: FoodExtractRequest):
    """
    Extract food names, quantities, and units from a natural language text log.
    Example: 'I ate 2 eggs and 250ml milk'
    """
    try:
        extracted = SpacyExtractorService.extract_foods(payload.text)
        return FoodExtractResponse(foods=extracted)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during food extraction: {str(e)}"
        )


@router.post("/classify-time", response_model=MealTimeClassifyResponse, status_code=status.HTTP_200_OK)
async def classify_meals_classify_time(payload: FoodExtractRequest):
    """
    Classify food items from natural language text into morning, afternoon, evening, and night meal time buckets.
    """
    try:
        classified = await MealTimeClassifierService.classify_meal_times(payload.text)
        return classified
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during meal time classification: {str(e)}"
        )


