import pytest
from unittest.mock import AsyncMock, MagicMock
from app.models.nutrition import Food
from app.services.fuzzy_matcher import FuzzyMatcherService

@pytest.mark.asyncio
async def test_fuzzy_matcher_service():
    """
    Test that the FuzzyMatcherService successfully ranks food items
    based on fuzzy similarity queries, including singular/plural forms.
    """
    mock_db = AsyncMock()
    
    import uuid
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    # Seed a mocked list of food items
    mock_foods = [
        Food(id=uuid.uuid4(), food_name="Egg, whole, raw, fresh", serving_size="1 large (50g)", calories=72.0, protein=6.3, carbs=0.36, fat=4.8, fiber=0.0, sugar=0.2, sodium=71.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Banana, raw", serving_size="1 medium (118g)", calories=105.0, protein=1.3, carbs=27.0, fat=0.4, fiber=3.1, sugar=14.4, sodium=1.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Milk, whole (3.25% fat)", serving_size="1 cup (244g)", calories=149.0, protein=7.7, carbs=11.7, fat=8.0, fiber=0.0, sugar=12.3, sodium=105.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Rice, white, cooked", serving_size="1 cup (186g)", calories=242.0, protein=4.4, carbs=53.0, fat=0.4, fiber=0.6, sugar=0.1, sodium=5.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Chicken breast, meat only, cooked", serving_size="100g", calories=165.0, protein=31.0, carbs=0.0, fat=3.6, fiber=0.0, sugar=0.0, sodium=74.0, created_at=now, updated_at=now),
    ]
    
    # Set up mock execute query response
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = mock_foods
    mock_db.execute.return_value = mock_result
    
    # Test match: "egg"
    results = await FuzzyMatcherService.match_food("egg", mock_db, limit=5)
    assert len(results) > 0
    assert results[0].food.food_name == "Egg, whole, raw, fresh"
    assert results[0].score >= 55.0
    
    # Test match: "eggs"
    results_plural = await FuzzyMatcherService.match_food("eggs", mock_db, limit=5)
    assert len(results_plural) > 0
    assert results_plural[0].food.food_name == "Egg, whole, raw, fresh"
    assert results_plural[0].score >= 50.0
    
    # Test match: "boiled egg"
    results_boiled = await FuzzyMatcherService.match_food("boiled egg", mock_db, limit=5)
    assert len(results_boiled) > 0
    egg_match = next((r for r in results_boiled if r.food.food_name == "Egg, whole, raw, fresh"), None)
    assert egg_match is not None
    assert egg_match.score >= 35.0  # partial match
