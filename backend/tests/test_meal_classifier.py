import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.meal_time_classifier import MealTimeClassifierService

client = TestClient(app)

@pytest.mark.asyncio
async def test_classify_meals_basic():
    """
    Test extraction and slot grouping from a standard text description containing explicit clues.
    """
    text = "I had 2 boiled eggs in the morning with a glass of milk and later ate a banana around noon."
    result = await MealTimeClassifierService.classify_meal_times(text)
    
    assert "2 boiled eggs" in result.morning
    assert "glass of milk" in result.morning
    assert "banana" in result.afternoon
    assert len(result.evening) == 0
    assert len(result.night) == 0


@pytest.mark.asyncio
async def test_classify_meals_implicit_inference():
    """
    Test fallback food-type inference when time is not explicitly mentioned.
    """
    text = "I ate oatmeal and eggs. I also had tea and cookies. Then I had steak."
    result = await MealTimeClassifierService.classify_meal_times(text)
    
    # oatmeal and eggs -> inferred morning
    assert "oatmeal" in result.morning or "eggs" in result.morning
    # tea and cookies -> inferred evening
    assert "tea" in result.evening
    assert "cookies" in result.evening
    # steak -> inferred night
    assert "steak" in result.night


@pytest.mark.asyncio
async def test_classify_meals_compound_splitting():
    """
    Test that compound food statements (e.g. "eggs and milk") split into separate entries.
    """
    text = "For breakfast I had eggs and toast."
    result = await MealTimeClassifierService.classify_meal_times(text)
    
    assert "eggs" in result.morning
    assert "toast" in result.morning


def test_api_classify_time_endpoint_success():
    """
    Test the POST /api/v1/foods/classify-time endpoint with a valid payload.
    """
    payload = {
        "text": "I had 2 boiled eggs in the morning with a glass of milk and later ate a banana around noon."
    }
    response = client.post("/api/v1/foods/classify-time", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert "morning" in data
    assert "afternoon" in data
    assert "evening" in data
    assert "night" in data
    
    assert "2 boiled eggs" in data["morning"]
    assert "glass of milk" in data["morning"]
    assert "banana" in data["afternoon"]
