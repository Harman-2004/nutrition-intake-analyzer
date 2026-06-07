import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.models.nutrition import Food
from app.schemas.nutrition import CalculatedFoodItemRequest
from app.services.nutrition_calculator import (
    parse_db_serving_size,
    calculate_scale_factor,
    NutritionCalculatorService
)

client = TestClient(app)

def test_parse_db_serving_size():
    """
    Test parsing logic for database serving_size values.
    """
    # 1. Parentheses format
    res1 = parse_db_serving_size("1 large (50g)")
    assert res1["weight"] == 50.0
    assert res1["weight_unit"] == "g"
    assert res1["count"] == 1.0
    assert res1["unit"] == "large"
    
    # 2. Fraction parentheses format
    res2 = parse_db_serving_size("1/2 cup (40g)")
    assert res2["weight"] == 40.0
    assert res2["weight_unit"] == "g"
    assert res2["count"] == 0.5
    assert res2["unit"] == "cup"
    
    # 3. Plain weight format
    res3 = parse_db_serving_size("100g")
    assert res3["weight"] == 100.0
    assert res3["weight_unit"] == "g"
    assert res3["count"] == 1.0
    assert res3["unit"] == "g"
    
    # 4. Household unit parentheses
    res4 = parse_db_serving_size("1 cup (240ml)")
    assert res4["weight"] == 240.0
    assert res4["weight_unit"] == "ml"
    assert res4["count"] == 1.0
    assert res4["unit"] == "cup"


def test_calculate_scale_factor():
    """
    Test calculation of the scaling factor based on user input and parsed DB serving.
    """
    # Case 1: Matching non-weight unit (e.g. 1.5 cups vs 1 cup)
    db_serving1 = {"weight": 186.0, "weight_unit": "g", "count": 1.0, "unit": "cup"}
    sf1 = calculate_scale_factor(1.5, "cups", db_serving1)
    assert sf1 == 1.5
    
    # Case 2: Standard item unit count (e.g. 2 eggs vs 1 large)
    db_serving2 = {"weight": 50.0, "weight_unit": "g", "count": 1.0, "unit": "large"}
    sf2 = calculate_scale_factor(2, "count", db_serving2)
    assert sf2 == 2.0
    
    # Case 3: Volume conversion (250ml milk vs 244g standard)
    db_serving3 = {"weight": 244.0, "weight_unit": "g", "count": 1.0, "unit": "cup"}
    sf3 = calculate_scale_factor(250, "ml", db_serving3)
    assert pytest.approx(sf3, rel=1e-4) == 250 / 244


@pytest.fixture
def mock_db():
    db = AsyncMock()
    import uuid
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    mock_foods = [
        Food(id=uuid.uuid4(), food_name="Egg, whole, raw, fresh", serving_size="1 large (50g)", calories=72.0, protein=6.3, carbs=0.36, fat=4.8, fiber=0.0, sugar=0.2, sodium=71.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Banana, raw", serving_size="1 medium (118g)", calories=105.0, protein=1.3, carbs=27.0, fat=0.4, fiber=3.1, sugar=14.4, sodium=1.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Milk, whole (3.25% fat)", serving_size="1 cup (244g)", calories=149.0, protein=7.7, carbs=11.7, fat=8.0, fiber=0.0, sugar=12.3, sodium=105.0, created_at=now, updated_at=now),
        Food(id=uuid.uuid4(), food_name="Chapati, whole wheat", serving_size="1 piece (40g)", calories=104.0, protein=3.1, carbs=22.0, fat=0.6, fiber=2.8, sugar=0.6, sodium=60.0, created_at=now, updated_at=now),
    ]
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = mock_foods
    db.execute.return_value = mock_result
    return db


@pytest.mark.asyncio
async def test_nutrition_calculator_service(mock_db):
    """
    Test that the service aggregates scaled values correctly.
    """
    foods_in = [
        CalculatedFoodItemRequest(food="egg", quantity=2, unit="count"),
        CalculatedFoodItemRequest(food="banana", quantity=1, unit="count"),
        CalculatedFoodItemRequest(food="milk", quantity=250, unit="ml")
    ]
    
    response = await NutritionCalculatorService.calculate_nutrition(foods_in, mock_db)
    
    assert len(response.foods) == 3
    assert response.foods[0].food == "egg"
    assert response.foods[0].calories == 144.0
    assert response.foods[1].food == "banana"
    assert response.foods[1].calories == 105.0
    assert response.foods[2].food == "milk"
    assert response.foods[2].calories == pytest.approx(152.66, abs=0.1)
    
    assert response.totals.calories == pytest.approx(401.66, abs=0.1)
    assert response.totals.protein == pytest.approx(21.79, abs=0.1)


def test_calculate_nutrition_endpoint_success(mock_db):
    """
    Test the POST /nutrition/calculate API endpoint.
    """
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        payload = {
            "foods": [
                {"food": "egg", "quantity": 2, "unit": "count"},
                {"food": "banana", "quantity": 1, "unit": "count"},
                {"food": "milk", "quantity": 250, "unit": "ml"}
            ]
        }
        response = client.post("/nutrition/calculate", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "foods" in data
        assert "totals" in data
        assert len(data["foods"]) == 3
        assert data["totals"]["calories"] == pytest.approx(401.66, abs=0.1)
    finally:
        app.dependency_overrides.clear()


def test_calculate_nutrition_endpoint_validation_error():
    """
    Test POST /nutrition/calculate endpoint validation error on bad request.
    """
    payload = {
        "foods": []
    }
    response = client.post("/nutrition/calculate", json=payload)
    assert response.status_code == 422
