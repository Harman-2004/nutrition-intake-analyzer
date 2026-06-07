from datetime import date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, func, delete

from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.models.nutrition import DietLog, FoodItem
from app.schemas.nutrition import (
    AnalyzeRequest,
    AnalyzeResponse,
    DietLogCreate,
    DietLogOut,
    DietLogDetails,
    NutritionSummary,
    DaySummary,
    MacroSummary,
    NutritionCalculateRequest,
    NutritionCalculateResponse,
    CalculatedFoodItemRequest,
    FoodItemCreate
)
from app.services.ai_parser import AIParserService
from app.services.spacy_extractor import SpacyExtractorService
from app.services.nutrition_calculator import NutritionCalculatorService
from app.services.diet_analysis import DietAnalysisService

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_diet_text(
    payload: AnalyzeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Analyze natural language diet description, estimate nutritional properties,
    and generate AI diet analysis and personalized recommendations using Gemini.
    """
    # 1. Extract food items from natural language text using spaCy and regex
    extracted_foods = SpacyExtractorService.extract_foods(payload.text)
    
    if not extracted_foods:
        # Fallback if no food items could be extracted
        fallback_item = FoodItemCreate(
            name="Generic Meal Log (Unidentified food)",
            quantity=1.0,
            unit="serving",
            calories=350.0,
            protein=15.0,
            carbs=40.0,
            fat=12.0
        )
        totals = NutritionTotals(
            calories=350.0, protein=15.0, carbs=40.0, fat=12.0, fiber=0.0, sugar=0.0, sodium=0.0
        )
        analysis_out = await DietAnalysisService.analyze_diet(payload.text, [], totals)
        return AnalyzeResponse(
            total_calories=350.0,
            total_protein=15.0,
            total_carbs=40.0,
            total_fat=12.0,
            total_fiber=0.0,
            total_sugar=0.0,
            total_sodium=0.0,
            food_items=[fallback_item],
            analysis=analysis_out
        )
        
    # 2. Map extracted foods to calculation request schema
    foods_req = [
        CalculatedFoodItemRequest(food=f.food, quantity=f.quantity, unit=f.unit)
        for f in extracted_foods
    ]
    
    # 3. Calculate scaled nutrition totals using the local database
    nutrition_res = await NutritionCalculatorService.calculate_nutrition(foods_req, db)
    
    # 4. Generate AI Diet Analysis using DietAnalysisService (Gemini Integration)
    analysis_out = await DietAnalysisService.analyze_diet(
        payload.text,
        extracted_foods,
        nutrition_res.totals
    )
    
    # 5. Map to response food items list
    food_items = [
        FoodItemCreate(
            name=f.matched_food or f.food,
            quantity=f.quantity,
            unit=f.unit,
            calories=f.calories,
            protein=f.protein,
            carbs=f.carbs,
            fat=f.fat
        ) for f in nutrition_res.foods
    ]
    
    return AnalyzeResponse(
        total_calories=nutrition_res.totals.calories,
        total_protein=nutrition_res.totals.protein,
        total_carbs=nutrition_res.totals.carbs,
        total_fat=nutrition_res.totals.fat,
        total_fiber=nutrition_res.totals.fiber,
        total_sugar=nutrition_res.totals.sugar,
        total_sodium=nutrition_res.totals.sodium,
        food_items=food_items,
        analysis=analysis_out
    )



@router.post("/logs", response_model=DietLogDetails, status_code=status.HTTP_201_CREATED)
async def create_diet_log(
    entry_in: DietLogCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Log and save a daily diet log along with individual parsed food items.
    """
    # Create the parent diet log
    db_entry = DietLog(
        user_id=current_user.id,
        raw_text=entry_in.raw_text,
        log_date=entry_in.log_date,
        total_calories=entry_in.total_calories,
        total_protein=entry_in.total_protein,
        total_carbs=entry_in.total_carbs,
        total_fat=entry_in.total_fat
    )
    db.add(db_entry)
    await db.flush()  # Flushes to db to generate db_entry.id for FKs
    
    # Create children food items
    for item in entry_in.food_items:
        db_item = FoodItem(
            diet_log_id=db_entry.id,
            name=item.name,
            quantity=item.quantity,
            unit=item.unit,
            calories=item.calories,
            protein=item.protein,
            carbs=item.carbs,
            fat=item.fat
        )
        db.add(db_item)
        
    await db.commit()
    await db.refresh(db_entry)
    
    # Reload with food items relationship populated
    result = await db.execute(
        select(DietLog)
        .filter(DietLog.id == db_entry.id)
    )
    loaded_entry = result.scalars().first()
    return loaded_entry


@router.put("/logs/{log_id}", response_model=DietLogDetails)
async def update_diet_log(
    log_id: str,
    entry_in: DietLogCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Update an existing daily diet log and replace its associated parsed food items.
    """
    # Find the existing log
    result = await db.execute(
        select(DietLog).filter(
            and_(DietLog.id == log_id, DietLog.user_id == current_user.id)
        )
    )
    db_log = result.scalars().first()
    if not db_log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Diet log not found or unauthorized access"
        )
        
    # Update properties
    db_log.raw_text = entry_in.raw_text
    db_log.log_date = entry_in.log_date
    db_log.total_calories = entry_in.total_calories
    db_log.total_protein = entry_in.total_protein
    db_log.total_carbs = entry_in.total_carbs
    db_log.total_fat = entry_in.total_fat
    
    # Delete existing food items linked to this log
    await db.execute(delete(FoodItem).filter(FoodItem.diet_log_id == db_log.id))
    
    # Insert new food items
    for item in entry_in.food_items:
        db_item = FoodItem(
            diet_log_id=db_log.id,
            name=item.name,
            quantity=item.quantity,
            unit=item.unit,
            calories=item.calories,
            protein=item.protein,
            carbs=item.carbs,
            fat=item.fat
        )
        db.add(db_item)
        
    await db.commit()
    await db.refresh(db_log)
    
    # Reload with relationship populated
    result = await db.execute(
        select(DietLog).filter(DietLog.id == db_log.id)
    )
    return result.scalars().first()


@router.get("/logs", response_model=List[DietLogOut])
async def read_diet_logs(
    start_date: Optional[date] = Query(None, description="Start filter date"),
    end_date: Optional[date] = Query(None, description="End filter date"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Get a list of daily diet logs saved by the current user.
    """
    query = select(DietLog).filter(DietLog.user_id == current_user.id)
    
    filters = []
    if start_date:
        filters.append(DietLog.log_date >= start_date)
    if end_date:
        filters.append(DietLog.log_date <= end_date)
        
    if filters:
        query = query.filter(and_(*filters))
        
    # Order by log date descending and creation descending
    query = query.order_by(DietLog.log_date.desc(), DietLog.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/logs/{log_id}", response_model=DietLogDetails)
async def read_diet_log(
    log_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Get details of a specific daily diet log, including individual parsed foods.
    """
    result = await db.execute(
        select(DietLog).filter(
            and_(DietLog.id == log_id, DietLog.user_id == current_user.id)
        )
    )
    entry = result.scalars().first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Diet log not found or unauthorized access"
        )
    return entry


@router.delete("/logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_diet_log(
    log_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Delete a daily diet log. Child food items cascade delete automatically.
    """
    result = await db.execute(
        select(DietLog).filter(
            and_(DietLog.id == log_id, DietLog.user_id == current_user.id)
        )
    )
    entry = result.scalars().first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Diet log not found or unauthorized access"
        )
        
    await db.delete(entry)
    await db.commit()
    return None


@router.get("/summary", response_model=NutritionSummary)
async def read_nutrition_summary(
    start_date: Optional[date] = Query(None, description="Start date for aggregation (default: 7 days ago)"),
    end_date: Optional[date] = Query(None, description="End date for aggregation (default: today)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Aggregate daily nutritional intake totals over a range of dates.
    """
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=6) # Default 7 days range
        
    # Select daily sum totals
    query = (
        select(
            DietLog.log_date,
            func.sum(DietLog.total_calories).label("calories"),
            func.sum(DietLog.total_protein).label("protein"),
            func.sum(DietLog.total_carbs).label("carbs"),
            func.sum(DietLog.total_fat).label("fat")
        )
        .filter(
            and_(
                DietLog.user_id == current_user.id,
                DietLog.log_date >= start_date,
                DietLog.log_date <= end_date
            )
        )
        .group_by(DietLog.log_date)
        .order_by(DietLog.log_date.asc())
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # Format daily logs and map
    daily_logs = []
    daily_dict = {row.log_date: row for row in rows}
    
    # Ensure every single date in range exists in output (even if 0 values)
    curr_date = start_date
    while curr_date <= end_date:
        row = daily_dict.get(curr_date)
        if row:
            daily_logs.append(
                DaySummary(
                    log_date=curr_date,
                    totals=MacroSummary(
                        calories=round(row.calories, 1),
                        protein=round(row.protein, 1),
                        carbs=round(row.carbs, 1),
                        fat=round(row.fat, 1)
                    )
                )
            )
        else:
            daily_logs.append(
                DaySummary(
                    log_date=curr_date,
                    totals=MacroSummary()
                )
            )
        curr_date += timedelta(days=1)
        
    # Calculate average daily intake
    num_days = len(daily_logs)
    avg_cal = sum(d.totals.calories for d in daily_logs) / num_days if num_days > 0 else 0
    avg_prot = sum(d.totals.protein for d in daily_logs) / num_days if num_days > 0 else 0
    avg_carb = sum(d.totals.carbs for d in daily_logs) / num_days if num_days > 0 else 0
    avg_fat = sum(d.totals.fat for d in daily_logs) / num_days if num_days > 0 else 0
    
    return NutritionSummary(
        start_date=start_date,
        end_date=end_date,
        daily_logs=daily_logs,
        average_daily_intake=MacroSummary(
            calories=round(avg_cal, 1),
            protein=round(avg_prot, 1),
            carbs=round(avg_carb, 1),
            fat=round(avg_fat, 1)
        ),
        daily_calorie_target=current_user.daily_calorie_target
    )


@router.post("/calculate", response_model=NutritionCalculateResponse, status_code=status.HTTP_200_OK)
async def calculate_nutrition_endpoint(
    payload: NutritionCalculateRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate scaled nutrition values (calories, protein, carbs, fat, fiber, sugar, sodium)
    for a list of natural language extracted foods by matching them to database catalog items.
    Visible in Swagger under /nutrition/calculate and /api/v1/nutrition/calculate.
    """
    try:
        return await NutritionCalculatorService.calculate_nutrition(payload.foods, db)
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during nutrition calculation: {str(e)}"
        )

