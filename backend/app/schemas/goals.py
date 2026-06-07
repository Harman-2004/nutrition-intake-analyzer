from pydantic import BaseModel, Field
from typing import List, Literal

class DailyNutritionInput(BaseModel):
    calories: float = Field(..., ge=0, description="Actual daily calories consumed (kcal)")
    protein: float = Field(..., ge=0, description="Actual daily protein consumed (g)")
    carbs: float = Field(..., ge=0, description="Actual daily carbohydrates consumed (g)")
    fat: float = Field(..., ge=0, description="Actual daily fat consumed (g)")

class GoalAnalysisRequest(BaseModel):
    age: int = Field(..., ge=1, le=120, description="Age in years")
    gender: Literal["male", "female"] = Field(..., description="Gender (male or female)")
    weight: float = Field(..., ge=1, le=500, description="Body weight in kilograms (kg)")
    height: float = Field(..., ge=30, le=300, description="Body height in centimeters (cm)")
    activity_level: Literal["sedentary", "light", "moderate", "active", "very_active"] = Field(
        ..., description="Daily physical activity level"
    )
    goal: Literal["weight_loss", "weight_gain", "maintenance", "muscle_gain"] = Field(
        ..., description="Target health goal"
    )
    daily_nutrition: DailyNutritionInput = Field(..., description="Actual daily nutrition consumed")

class GoalAnalysisResponse(BaseModel):
    bmr: float = Field(..., description="Basal Metabolic Rate (kcal)")
    tdee: float = Field(..., description="Total Daily Energy Expenditure (kcal)")
    target_calories: float = Field(..., description="Target daily calorie intake (kcal)")
    recommended_protein: float = Field(..., description="Target daily protein intake (g)")
    recommended_carbs: float = Field(..., description="Target daily carbohydrates intake (g)")
    recommended_fat: float = Field(..., description="Target daily fat intake (g)")
    protein_gap: float = Field(..., description="Difference between actual and target protein (g)")
    calorie_gap: float = Field(..., description="Difference between actual and target calories (kcal)")
    carb_gap: float = Field(..., description="Difference between actual and target carbohydrates (g)")
    fat_gap: float = Field(..., description="Difference between actual and target fat (g)")
    assessment: str = Field(..., description="Qualitative nutrition assessment")
    recommendations: List[str] = Field(..., description="Actionable personalized nutrition recommendations")
