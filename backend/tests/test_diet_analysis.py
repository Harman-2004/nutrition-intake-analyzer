import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import get_db
from app.models.nutrition import Food
from app.schemas.nutrition import ExtractedFoodDetail, NutritionTotals, CalculatedFoodItemRequest
from app.services.diet_analysis import DietAnalysisService

client = TestClient(app)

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
async def test_generate_mock_analysis():
    """
    Test fallback mock analysis logic.
    """
    foods = [
        ExtractedFoodDetail(food="egg", quantity=2, unit="count"),
        ExtractedFoodDetail(food="milk", quantity=250, unit="ml")
    ]
    totals = NutritionTotals(
        calories=350.0, protein=15.0, carbs=10.0, fat=12.0, fiber=2.0, sugar=5.0, sodium=2000.0
    )
    
    analysis = DietAnalysisService._generate_mock_analysis("I ate 2 eggs and milk", foods, totals)
    assert "Includes key whole food items." in analysis.strengths
    assert "High sodium level." in analysis.weaknesses
    assert "Sodium intake is elevated. Restrict added salt and processed items." in analysis.micronutrient_concerns


@pytest.mark.asyncio
@patch("app.services.diet_analysis.genai.Client")
async def test_analyze_diet_with_api_key(mock_genai_client_class):
    """
    Test analyze_diet when GEMINI_API_KEY is present and mock the API response.
    """
    # Setup mock Client instance
    mock_client_instance = MagicMock()
    mock_genai_client_class.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.text = (
        '{"strengths": ["Good protein"], "weaknesses": ["High sodium"], '
        '"protein_assessment": "Adequate", "calorie_assessment": "Appropriate", '
        '"micronutrient_concerns": ["Sodium excess"], "personalized_recommendations": ["Drink water"]}'
    )
    mock_client_instance.models.generate_content.return_value = mock_response
    
    foods = [ExtractedFoodDetail(food="egg", quantity=2, unit="count")]
    totals = NutritionTotals(
        calories=144.0, protein=12.6, carbs=0.72, fat=9.6, fiber=0.0, sugar=0.4, sodium=142.0
    )
    
    # Temporarily set API key
    with patch.dict("os.environ", {"GEMINI_API_KEY": "fake_key"}):
        analysis = await DietAnalysisService.analyze_diet("2 eggs", foods, totals)
        
    assert analysis.strengths == ["Good protein"]
    assert analysis.weaknesses == ["High sodium"]
    assert analysis.protein_assessment == "Adequate"
    assert analysis.calorie_assessment == "Appropriate"
    assert analysis.micronutrient_concerns == ["Sodium excess"]
    assert analysis.personalized_recommendations == ["Drink water"]


def test_analyze_diet_endpoint(mock_db):
    """
    Test the POST /api/v1/nutrition/analyze endpoint which combines NLP, DB, and AI.
    """
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        from app.api.deps import get_current_user
        from app.models.user import User
        import uuid
        from datetime import datetime, timezone
        dummy_user = User(
            id=uuid.uuid4(), 
            email="test@example.com", 
            daily_calorie_target=2000,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        app.dependency_overrides[get_current_user] = lambda: dummy_user
        
        payload = {
            "text": "I ate 2 eggs and 250ml milk"
        }
        
        response = client.post("/api/v1/nutrition/analyze", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert "total_calories" in data
        assert "food_items" in data
        assert "analysis" in data
        assert len(data["food_items"]) == 2
        assert "strengths" in data["analysis"]
        assert "personalized_recommendations" in data["analysis"]
    finally:
        app.dependency_overrides.clear()
