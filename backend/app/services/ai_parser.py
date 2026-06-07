import re
from typing import List, Dict, Any
from app.schemas.nutrition import AnalyzeResponse, FoodItemCreate

# Simple database of keyword mock values for simulation
MOCK_FOOD_DATABASE = {
    "egg": {"name": "Large Scrambled Egg", "quantity": 1.0, "unit": "piece", "calories": 70.0, "protein": 6.0, "carbs": 0.5, "fat": 5.0},
    "toast": {"name": "Whole Wheat Toast", "quantity": 1.0, "unit": "slice", "calories": 80.0, "protein": 3.0, "carbs": 15.0, "fat": 1.0},
    "oatmeal": {"name": "Cooked Oatmeal", "quantity": 1.0, "unit": "bowl", "calories": 150.0, "protein": 5.0, "carbs": 27.0, "fat": 2.5},
    "milk": {"name": "Semi-skimmed Milk", "quantity": 200.0, "unit": "ml", "calories": 100.0, "protein": 6.8, "carbs": 9.6, "fat": 3.6},
    "banana": {"name": "Medium Banana", "quantity": 1.0, "unit": "piece", "calories": 105.0, "protein": 1.3, "carbs": 27.0, "fat": 0.3},
    "coffee": {"name": "Black Coffee", "quantity": 1.0, "unit": "cup", "calories": 2.0, "protein": 0.2, "carbs": 0.0, "fat": 0.0},
    "chicken curry": {"name": "Chicken Curry", "quantity": 1.0, "unit": "serving", "calories": 280.0, "protein": 28.0, "carbs": 10.0, "fat": 14.0},
    "chicken": {"name": "Grilled Chicken Breast", "quantity": 150.0, "unit": "g", "calories": 250.0, "protein": 46.0, "carbs": 0.0, "fat": 6.0},
    "salad": {"name": "Mixed Green Salad with Olive Oil", "quantity": 1.0, "unit": "plate", "calories": 120.0, "protein": 2.0, "carbs": 8.0, "fat": 10.0},
    "rice": {"name": "Cooked Brown Rice", "quantity": 1.0, "unit": "cup", "calories": 215.0, "protein": 5.0, "carbs": 45.0, "fat": 1.6},
    "apple": {"name": "Medium Red Apple", "quantity": 1.0, "unit": "piece", "calories": 95.0, "protein": 0.5, "carbs": 25.0, "fat": 0.3},
    "salmon": {"name": "Baked Salmon Fillet", "quantity": 120.0, "unit": "g", "calories": 240.0, "protein": 26.0, "carbs": 0.0, "fat": 15.0},
    "avocado": {"name": "Fresh Avocado", "quantity": 0.5, "unit": "piece", "calories": 120.0, "protein": 1.5, "carbs": 6.0, "fat": 11.0},
    "chapati": {"name": "Whole Wheat Chapati", "quantity": 1.0, "unit": "piece", "calories": 80.0, "protein": 3.0, "carbs": 15.0, "fat": 0.5},
    "roti": {"name": "Whole Wheat Roti", "quantity": 1.0, "unit": "piece", "calories": 80.0, "protein": 3.0, "carbs": 15.0, "fat": 0.5},
    "rotis": {"name": "Whole Wheat Roti", "quantity": 1.0, "unit": "piece", "calories": 80.0, "protein": 3.0, "carbs": 15.0, "fat": 0.5},
    "poha": {"name": "Cooked Poha", "quantity": 1.0, "unit": "plate", "calories": 250.0, "protein": 3.5, "carbs": 45.0, "fat": 6.0},
    "tea": {"name": "Milk Tea", "quantity": 1.0, "unit": "cup", "calories": 60.0, "protein": 1.5, "carbs": 8.0, "fat": 2.2},
    "dal": {"name": "Yellow Dal", "quantity": 1.0, "unit": "bowl", "calories": 150.0, "protein": 8.0, "carbs": 24.0, "fat": 2.0},
    "curry": {"name": "Mixed Vegetable Curry", "quantity": 1.0, "unit": "serving", "calories": 180.0, "protein": 4.0, "carbs": 18.0, "fat": 9.0},
}


class AIParserService:
    @staticmethod
    def parse_diet_text(text: str) -> AnalyzeResponse:
        """
        Simulate an AI parsing a daily natural language diet log into structured foods.
        Looks for matches in a local mock database.
        """
        cleaned_text = text.lower()
        parsed_items: List[FoodItemCreate] = []
        
        # Sort keywords by length descending to match multi-word entries (like "chicken curry") first
        sorted_keywords = sorted(MOCK_FOOD_DATABASE.keys(), key=len, reverse=True)
        temp_text = cleaned_text

        # Search for known items
        for keyword in sorted_keywords:
            item_def = MOCK_FOOD_DATABASE[keyword]
            # Matches exact word patterns, optionally plural
            pattern = rf"\b{keyword}s?\b"
            match = re.search(pattern, temp_text)
            
            if match:
                # We can adjust quantity based on text preceding the match
                # Let's extract the local context around the match to look for numbers
                match_start = match.start()
                context = temp_text[max(0, match_start - 12):match_start]
                
                item_qty = item_def["quantity"]
                scale = 1.0
                
                # Check context for numbers or terms
                if "two" in context or "2 " in context or "double" in context:
                    scale = 2.0
                elif "three" in context or "3 " in context:
                    scale = 3.0
                elif "four" in context or "4 " in context:
                    scale = 4.0
                elif "half" in context or "0.5 " in context:
                    scale = 0.5

                parsed_items.append(
                    FoodItemCreate(
                        name=item_def["name"],
                        quantity=item_qty * scale,
                        unit=item_def["unit"],
                        calories=round(item_def["calories"] * scale, 1),
                        protein=round(item_def["protein"] * scale, 1),
                        carbs=round(item_def["carbs"] * scale, 1),
                        fat=round(item_def["fat"] * scale, 1),
                    )
                )
                # Mask out matched segment to prevent sub-keywords matching
                temp_text = re.sub(pattern, " [matched] ", temp_text)

        # Fallback if no keywords matched
        if not parsed_items:
            parsed_items.append(
                FoodItemCreate(
                    name="Generic Meal Log (Unidentified food)",
                    quantity=1.0,
                    unit="serving",
                    calories=350.0,
                    protein=15.0,
                    carbs=40.0,
                    fat=12.0
                )
            )

        # Calculate totals
        total_cal = sum(item.calories for item in parsed_items)
        total_protein = sum(item.protein for item in parsed_items)
        total_carbs = sum(item.carbs for item in parsed_items)
        total_fat = sum(item.fat for item in parsed_items)

        return AnalyzeResponse(
            total_calories=round(total_cal, 1),
            total_protein=round(total_protein, 1),
            total_carbs=round(total_carbs, 1),
            total_fat=round(total_fat, 1),
            food_items=parsed_items
        )
