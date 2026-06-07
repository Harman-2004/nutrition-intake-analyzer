import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.nutrition import Food

logger = logging.getLogger(__name__)

USDA_SEED_DATA = [
    # Core Required Foods
    {
        "food_name": "Egg, whole, raw, fresh",
        "serving_size": "1 large (50g)",
        "calories": 72.0, "protein": 6.3, "carbs": 0.36, "fat": 4.8, "fiber": 0.0, "sugar": 0.2, "sodium": 71.0
    },
    {
        "food_name": "Banana, raw",
        "serving_size": "1 medium (118g)",
        "calories": 105.0, "protein": 1.3, "carbs": 27.0, "fat": 0.4, "fiber": 3.1, "sugar": 14.4, "sodium": 1.0
    },
    {
        "food_name": "Milk, whole (3.25% fat)",
        "serving_size": "1 cup (244g)",
        "calories": 149.0, "protein": 7.7, "carbs": 11.7, "fat": 8.0, "fiber": 0.0, "sugar": 12.3, "sodium": 105.0
    },
    {
        "food_name": "Rice, white, cooked",
        "serving_size": "1 cup (186g)",
        "calories": 242.0, "protein": 4.4, "carbs": 53.2, "fat": 0.4, "fiber": 0.6, "sugar": 0.1, "sodium": 0.0
    },
    {
        "food_name": "Chicken breast, meat only, cooked",
        "serving_size": "100g",
        "calories": 165.0, "protein": 31.0, "carbs": 0.0, "fat": 3.6, "fiber": 0.0, "sugar": 0.0, "sodium": 74.0
    },
    {
        "food_name": "Chapati, whole wheat",
        "serving_size": "1 piece (40g)",
        "calories": 104.0, "protein": 3.1, "carbs": 22.0, "fat": 0.6, "fiber": 2.8, "sugar": 0.6, "sodium": 60.0
    },
    {
        "food_name": "Roti, whole wheat",
        "serving_size": "1 piece (40g)",
        "calories": 80.0, "protein": 3.0, "carbs": 15.0, "fat": 0.5, "fiber": 2.0, "sugar": 0.5, "sodium": 50.0
    },
    {
        "food_name": "Poha, cooked",
        "serving_size": "1 plate (150g)",
        "calories": 250.0, "protein": 3.5, "carbs": 45.0, "fat": 6.0, "fiber": 1.5, "sugar": 1.0, "sodium": 350.0
    },
    {
        "food_name": "Tea, milk, brewed",
        "serving_size": "1 cup (150ml)",
        "calories": 60.0, "protein": 1.5, "carbs": 8.0, "fat": 2.2, "fiber": 0.0, "sugar": 6.0, "sodium": 25.0
    },
    {
        "food_name": "Paneer (Indian Cottage Cheese)",
        "serving_size": "100g",
        "calories": 265.0, "protein": 18.3, "carbs": 1.2, "fat": 20.8, "fiber": 0.0, "sugar": 0.0, "sodium": 15.0
    },
    {
        "food_name": "Dal, yellow, cooked",
        "serving_size": "1 cup (240g)",
        "calories": 278.0, "protein": 16.8, "carbs": 48.0, "fat": 3.6, "fiber": 14.4, "sugar": 1.2, "sodium": 528.0
    },
    {
        "food_name": "Mixed Green Salad with Olive Oil",
        "serving_size": "1 plate (150g)",
        "calories": 120.0, "protein": 2.0, "carbs": 8.0, "fat": 10.0, "fiber": 2.5, "sugar": 1.5, "sodium": 120.0
    },
    {
        "food_name": "Apple, raw, with skin",
        "serving_size": "1 medium (182g)",
        "calories": 95.0, "protein": 0.5, "carbs": 25.0, "fat": 0.3, "fiber": 4.4, "sugar": 18.9, "sodium": 2.0
    },
    {
        "food_name": "Oats, rolled, raw",
        "serving_size": "1/2 cup (40g)",
        "calories": 154.0, "protein": 5.3, "carbs": 27.4, "fat": 2.6, "fiber": 4.0, "sugar": 0.4, "sodium": 1.0
    },

    # Additional Curated Seed Foods
    {
        "food_name": "Oatmeal, cooked",
        "serving_size": "1 cup (234g)",
        "calories": 166.0, "protein": 5.9, "carbs": 28.1, "fat": 3.3, "fiber": 4.0, "sugar": 0.5, "sodium": 5.0
    },
    {
        "food_name": "Rice, brown, cooked",
        "serving_size": "1 cup (195g)",
        "calories": 216.0, "protein": 5.0, "carbs": 44.8, "fat": 1.8, "fiber": 3.5, "sugar": 0.7, "sodium": 10.0
    },
    {
        "food_name": "Broccoli, raw",
        "serving_size": "1 cup (91g)",
        "calories": 31.0, "protein": 2.5, "carbs": 6.0, "fat": 0.3, "fiber": 2.4, "sugar": 1.5, "sodium": 30.0
    },
    {
        "food_name": "Spinach, raw",
        "serving_size": "2 cups (60g)",
        "calories": 14.0, "protein": 1.7, "carbs": 2.2, "fat": 0.2, "fiber": 1.3, "sugar": 0.2, "sodium": 47.0
    },
    {
        "food_name": "Salmon, wild, cooked",
        "serving_size": "3 oz (85g)",
        "calories": 155.0, "protein": 21.3, "carbs": 0.0, "fat": 6.8, "fiber": 0.0, "sugar": 0.0, "sodium": 51.0
    },
    {
        "food_name": "Almonds, raw",
        "serving_size": "1 oz (28g)",
        "calories": 164.0, "protein": 6.0, "carbs": 6.1, "fat": 14.2, "fiber": 3.5, "sugar": 1.2, "sodium": 0.0
    },
    {
        "food_name": "Greek yogurt, plain, nonfat",
        "serving_size": "1 container (170g)",
        "calories": 100.0, "protein": 17.0, "carbs": 6.0, "fat": 0.0, "fiber": 0.0, "sugar": 5.4, "sodium": 61.0
    },
    {
        "food_name": "Peanut butter, smooth",
        "serving_size": "2 tbsp (32g)",
        "calories": 188.0, "protein": 8.0, "carbs": 6.4, "fat": 16.0, "fiber": 1.9, "sugar": 2.9, "sodium": 137.0
    },
    {
        "food_name": "Olive oil, extra virgin",
        "serving_size": "1 tbsp (14g)",
        "calories": 119.0, "protein": 0.0, "carbs": 0.0, "fat": 13.5, "fiber": 0.0, "sugar": 0.0, "sodium": 0.0
    },
    {
        "food_name": "Coffee, black, brewed",
        "serving_size": "1 cup (240ml)",
        "calories": 2.0, "protein": 0.2, "carbs": 0.0, "fat": 0.0, "fiber": 0.0, "sugar": 0.0, "sodium": 5.0
    }
]

class USDASeederService:
    @staticmethod
    async def seed_database(db: AsyncSession):
        """
        Populate the foods table with USDA FoodData Central items on startup if empty.
        """
        try:
            logger.info("Checking and seeding USDA FoodData Central dataset...")
            for item in USDA_SEED_DATA:
                stmt = select(Food).filter(Food.food_name.ilike(item["food_name"]))
                result = await db.execute(stmt)
                existing = result.scalars().first()
                if not existing:
                    food_obj = Food(**item)
                    db.add(food_obj)
                    logger.info("Seeded new food entry: %s", item["food_name"])
            await db.commit()
            logger.info("Completed USDA FoodData Central dataset check/seeding.")
        except Exception as e:
            logger.error("Error seeding USDA FoodData Central dataset: %s", str(e))
            await db.rollback()
            raise
