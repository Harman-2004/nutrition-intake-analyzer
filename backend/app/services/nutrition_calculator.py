import re
from typing import List, Dict, Any, Union
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.schemas.nutrition import (
    CalculatedFoodItemRequest,
    CalculatedFoodItemDetail,
    NutritionTotals,
    NutritionCalculateResponse
)
from app.services.fuzzy_matcher import FuzzyMatcherService
from app.services.spacy_extractor import parse_number

# Regex to parse the weight/volume inside parentheses, e.g. "(50g)", "(240ml)"
WEIGHT_PAREN_RE = re.compile(r'\(\s*(\d+(?:\.\d+)?)\s*(g|ml|oz)\s*\)', re.IGNORECASE)

# Regex to parse a plain weight/volume, e.g. "100g", "250 ml", "3 oz"
WEIGHT_PLAIN_RE = re.compile(r'^(\d+(?:\.\d+)?)\s*(g|ml|oz)$', re.IGNORECASE)

# Regex to parse count and unit, e.g. "1 large", "1/2 cup", "1 piece", "2 cups"
COUNT_UNIT_RE = re.compile(r'^(?P<qty>\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)\s+(?P<unit>[a-zA-Z]+)', re.IGNORECASE)

def parse_db_serving_size(serving_str: str) -> dict:
    """
    Parses database serving_size into:
    {
       "weight": float,       # in g or ml or oz
       "weight_unit": str,    # 'g', 'ml', 'oz'
       "count": float,        # count of items/cups/etc. if present
       "unit": str            # unit name, e.g. 'cup', 'large', 'piece'
    }
    """
    serving_str = serving_str.strip()
    res = {
        "weight": None,
        "weight_unit": None,
        "count": None,
        "unit": None
    }
    
    # 1. Look for weight/volume inside parentheses, e.g., "1 large (50g)", "1 cup (244g)"
    paren_match = WEIGHT_PAREN_RE.search(serving_str)
    if paren_match:
        res["weight"] = float(paren_match.group(1))
        res["weight_unit"] = paren_match.group(2).lower()
        
        # Strip the parentheses part to parse the count and unit
        prefix = WEIGHT_PAREN_RE.sub('', serving_str).strip()
        count_match = COUNT_UNIT_RE.match(prefix)
        if count_match:
            qty_val = parse_number(count_match.group("qty"))
            res["count"] = float(qty_val) if qty_val else 1.0
            res["unit"] = count_match.group("unit").lower().rstrip('s')
        else:
            # Try to parse just a number at the start
            num_match = re.match(r'^(\d+(?:\s+\d+/\d+|\/\d+|\.\d+)?)\s*$', prefix)
            if num_match:
                qty_val = parse_number(num_match.group(1))
                res["count"] = float(qty_val) if qty_val else 1.0
                res["unit"] = "count"
            else:
                res["count"] = 1.0
                res["unit"] = "count"
            
    # 2. Look for plain weight/volume, e.g., "100g", "250ml"
    else:
        plain_match = WEIGHT_PLAIN_RE.match(serving_str)
        if plain_match:
            res["weight"] = float(plain_match.group(1))
            res["weight_unit"] = plain_match.group(2).lower()
            res["count"] = 1.0
            res["unit"] = res["weight_unit"]
        else:
            # Try count and unit only, e.g., "1 piece", "1 banana"
            count_match = COUNT_UNIT_RE.match(serving_str)
            if count_match:
                qty_val = parse_number(count_match.group("qty"))
                res["count"] = float(qty_val) if qty_val else 1.0
                res["unit"] = count_match.group("unit").lower().rstrip('s')
            else:
                # Fallback: treat the entire string as 1 serving
                res["count"] = 1.0
                res["unit"] = "serving"
                
    return res

def calculate_scale_factor(user_qty: float, user_unit: str, db_serving: dict) -> float:
    user_unit = user_unit.lower().rstrip('s')
    db_unit = db_serving["unit"]
    
    # Standard household unit conversion factor to equivalent grams/ml
    HOUSEHOLD_UNIT_TO_BASE = {
        "cup": 240.0,
        "bowl": 240.0,
        "glass": 240.0,
        "slice": 40.0,
        "piece": 40.0,
        "tbsp": 15.0,
        "tsp": 5.0,
        "can": 355.0,
        "bottle": 500.0,
        "g": 1.0,
        "ml": 1.0,
        "oz": 28.35,
        "kg": 1000.0,
        "l": 1000.0,
    }
    
    # Rule 1: If user unit matches the DB non-weight unit name (e.g. cup == cup, piece == piece)
    if db_unit and user_unit == db_unit and db_serving["count"]:
        return user_qty / db_serving["count"]
        
    # Rule 2: If user unit is count/piece/serving and DB unit is count/piece/large/medium/etc.
    item_units = {"count", "piece", "serving", "unit", "large", "medium", "small"}
    if user_unit in item_units and (db_unit in item_units or db_unit is None or db_unit == "serving"):
        db_count = db_serving["count"] or 1.0
        return user_qty / db_count
        
    # Rule 3: If user unit is a weight/volume unit (g, ml, oz) OR a household unit,
    # and the DB serving has a gram/ml weight
    if db_serving["weight"] and db_serving["weight_unit"]:
        # Convert user quantity to equivalent base (g or ml)
        user_base_factor = HOUSEHOLD_UNIT_TO_BASE.get(user_unit, 1.0)
        # If user unit is 'count' but DB is 'g', treat 1 count as 1 DB serving
        if user_unit in {"count", "piece", "serving"}:
            return user_qty
            
        user_qty_in_base = user_qty * user_base_factor
        
        # Convert DB weight to equivalent base unit
        db_weight = db_serving["weight"]
        db_base_factor = HOUSEHOLD_UNIT_TO_BASE.get(db_serving["weight_unit"], 1.0)
        db_qty_in_base = db_weight * db_base_factor
        
        if db_qty_in_base > 0:
            return user_qty_in_base / db_qty_in_base

    # Rule 4: Fallback to simple ratio against DB count
    db_count = db_serving["count"] or 1.0
    return user_qty / db_count

class NutritionCalculatorService:
    @staticmethod
    async def calculate_nutrition(
        foods_in: List[CalculatedFoodItemRequest],
        db: AsyncSession
    ) -> NutritionCalculateResponse:
        """
        Matches list of extracted foods against catalog using fuzzy matching,
        scales nutrition based on quantity/unit, and returns totals.
        """
        calculated_foods = []
        
        total_calories = 0.0
        total_protein = 0.0
        total_carbs = 0.0
        total_fat = 0.0
        total_fiber = 0.0
        total_sugar = 0.0
        total_sodium = 0.0
        
        for item in foods_in:
            # Match using FuzzyMatcher
            matches = await FuzzyMatcherService.match_food(item.food, db, limit=1)
            if not matches or matches[0].score < 40.0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Could not match food item '{item.food}' with any catalog food item. Please refine the query."
                )
                
            matched_food = matches[0].food
            
            # Parse DB serving size
            db_serving = parse_db_serving_size(matched_food.serving_size)
            
            # Calculate scale factor
            scale_factor = calculate_scale_factor(item.quantity, item.unit, db_serving)
            
            # Scale nutrients
            calories = round(matched_food.calories * scale_factor, 2)
            protein = round(matched_food.protein * scale_factor, 2)
            carbs = round(matched_food.carbs * scale_factor, 2)
            fat = round(matched_food.fat * scale_factor, 2)
            fiber = round((matched_food.fiber or 0.0) * scale_factor, 2)
            sugar = round((matched_food.sugar or 0.0) * scale_factor, 2)
            sodium = round((matched_food.sodium or 0.0) * scale_factor, 2)
            
            # Add to list
            calculated_foods.append(
                CalculatedFoodItemDetail(
                    food=item.food,
                    quantity=item.quantity,
                    unit=item.unit,
                    matched_food=matched_food.food_name,
                    calories=calories,
                    protein=protein,
                    carbs=carbs,
                    fat=fat,
                    fiber=fiber,
                    sugar=sugar,
                    sodium=sodium
                )
            )
            
            # Accumulate totals
            total_calories += calories
            total_protein += protein
            total_carbs += carbs
            total_fat += fat
            total_fiber += fiber
            total_sugar += sugar
            total_sodium += sodium
            
        totals = NutritionTotals(
            calories=round(total_calories, 2),
            protein=round(total_protein, 2),
            carbs=round(total_carbs, 2),
            fat=round(total_fat, 2),
            fiber=round(total_fiber, 2),
            sugar=round(total_sugar, 2),
            sodium=round(total_sodium, 2)
        )
        
        return NutritionCalculateResponse(foods=calculated_foods, totals=totals)
