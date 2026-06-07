from fastapi import APIRouter, status, HTTPException
from app.schemas.goals import GoalAnalysisRequest, GoalAnalysisResponse
from app.services.goal_analysis import GoalAnalysisService

router = APIRouter()

@router.post("/analyze", response_model=GoalAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_health_goals(payload: GoalAnalysisRequest):
    """
    Analyze the user's daily macronutrient and calorie intake relative to BMR, TDEE,
    and goal-based (weight loss, weight gain, maintenance, muscle gain) dietary requirements.
    """
    try:
        return GoalAnalysisService.analyze_goal(payload)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during goal analysis calculation: {str(e)}"
        )
