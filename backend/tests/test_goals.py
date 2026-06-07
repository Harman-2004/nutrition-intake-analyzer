import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.goal_analysis import GoalAnalysisService
from app.schemas.goals import GoalAnalysisRequest, DailyNutritionInput

client = TestClient(app)

def test_goal_analysis_service_calculations():
    """
    Test BMR, TDEE, recommended macros, and gaps calculations with example values.
    Example: 22yo male, 75kg, 178cm, moderate activity, muscle gain.
    """
    payload = GoalAnalysisRequest(
        age=22,
        gender="male",
        weight=75.0,
        height=178.0,
        activity_level="moderate",
        goal="muscle_gain",
        daily_nutrition=DailyNutritionInput(
            calories=2200.0,
            protein=95.0,
            carbs=250.0,
            fat=60.0
        )
    )
    
    response = GoalAnalysisService.analyze_goal(payload)
    
    # BMR: 10 * 75 + 6.25 * 178 - 5 * 22 + 5 = 750 + 1112.5 - 110 + 5 = 1757.5
    assert response.bmr == 1757.5
    # TDEE: 1757.5 * 1.55 = 2724.125
    assert response.tdee == 2724.12
    # Target Calories (muscle_gain surplus = +300): 2724.125 + 300 = 3024.125
    assert response.target_calories == 3024.12
    # Recommended Protein: 75 * 2.2 = 165.0
    assert response.recommended_protein == 165.0
    # Recommended Fat: (3024.125 * 0.25) / 9 = 84.00
    assert response.recommended_fat == 84.0
    # Recommended Carbs: (3024.125 - 660.0 - 756.0) / 4 = 1608.125 / 4 = 402.03
    assert response.recommended_carbs in (402.02, 402.03)
    
    # Gaps (actual - recommended)
    assert response.calorie_gap == pytest.approx(2200.0 - 3024.12, abs=0.1)
    assert response.protein_gap == pytest.approx(95.0 - 165.0, abs=0.1)
    assert response.carb_gap == pytest.approx(250.0 - 402.03, abs=0.1)
    assert response.fat_gap == pytest.approx(60.0 - 84.0, abs=0.1)
    
    # Verify assessment and recommendations are generated
    assert "calorie intake is in a deficit" in response.assessment
    assert len(response.recommendations) > 0


def test_goal_analysis_service_female():
    """
    Test BMR calculation using Mifflin-St Jeor for a female subject.
    """
    payload = GoalAnalysisRequest(
        age=30,
        gender="female",
        weight=60.0,
        height=165.0,
        activity_level="sedentary",
        goal="weight_loss",
        daily_nutrition=DailyNutritionInput(
            calories=1300.0,
            protein=70.0,
            carbs=150.0,
            fat=45.0
        )
    )
    
    response = GoalAnalysisService.analyze_goal(payload)
    
    # BMR: 10 * 60 + 6.25 * 165 - 5 * 30 - 161 = 600 + 1031.25 - 150 - 161 = 1320.25
    assert response.bmr == 1320.25
    # TDEE: 1320.25 * 1.2 = 1584.3
    assert response.tdee == 1584.3
    # Target Calories (weight_loss deficit = -500): 1584.3 - 500 = 1084.3 -> Safe female minimum = 1200
    assert response.target_calories == 1200.0


def test_api_goal_analyze_endpoint():
    """
    Test the POST /api/v1/goals/analyze API endpoint.
    """
    payload = {
        "age": 22,
        "gender": "male",
        "weight": 75,
        "height": 178,
        "activity_level": "moderate",
        "goal": "muscle_gain",
        "daily_nutrition": {
            "calories": 2200,
            "protein": 95,
            "carbs": 250,
            "fat": 60
        }
    }
    
    response = client.post("/api/v1/goals/analyze", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["bmr"] == 1757.5
    assert data["tdee"] == 2724.12
    assert data["target_calories"] == 3024.12
    assert "protein_gap" in data
    assert "assessment" in data
    assert len(data["recommendations"]) > 0


def test_api_goal_analyze_validation_error():
    """
    Test that invalid request parameters trigger a 422 Unprocessable Entity error.
    """
    # Missing daily_nutrition and invalid age
    payload = {
        "age": -5,
        "gender": "unknown",
        "weight": 75,
        "height": 178,
        "activity_level": "moderate",
        "goal": "muscle_gain"
    }
    
    response = client.post("/api/v1/goals/analyze", json=payload)
    assert response.status_code == 422
