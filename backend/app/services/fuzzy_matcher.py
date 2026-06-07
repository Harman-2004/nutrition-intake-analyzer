import logging
from rapidfuzz import process, fuzz
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.nutrition import Food
from app.schemas.nutrition import FoodMatchItem
from typing import List

logger = logging.getLogger(__name__)

class FuzzyMatcherService:
    @staticmethod
    async def match_food(query: str, db: AsyncSession, limit: int = 5) -> List[FoodMatchItem]:
        """
        Fuzzy match query against all foods in the database using RapidFuzz WRatio.
        Returns the top `limit` matching items with similarity scores.
        """
        cleaned_query = query.strip()
        if not cleaned_query:
            return []
            
        # 1. Fetch all foods from database
        stmt = select(Food)
        result = await db.execute(stmt)
        foods = result.scalars().all()
        
        if not foods:
            return []
            
        # 2. Build map of food_name -> Food object
        food_map = {food.food_name: food for food in foods}
        choices = list(food_map.keys())
        
        # 3. Perform fuzzy matching using WRatio
        # WRatio is highly resilient to plural forms, word ordering, and spelling mistakes
        matches = process.extract(
            cleaned_query,
            choices,
            scorer=fuzz.WRatio,
            limit=limit
        )
        
        # 4. Map back to FoodMatchItem list
        results = []
        for match_name, score, _ in matches:
            food_obj = food_map[match_name]
            results.append(
                FoodMatchItem(
                    food=food_obj,
                    score=round(score, 2)
                )
            )
            
        return results
