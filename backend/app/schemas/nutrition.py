import uuid
from datetime import date, datetime
from typing import List, Optional, Union
from pydantic import BaseModel, Field


# --- Food Item Schemas ---
class FoodItemBase(BaseModel):
    name: str = Field(..., description="Name of the food item")
    quantity: float = Field(default=1.0, description="Amount/quantity of the food")
    unit: str = Field(..., description="Measurement unit (e.g. piece, g, cup, slice)")
    calories: float = Field(..., ge=0, description="Calories in kcal")
    protein: float = Field(..., ge=0, description="Protein in grams")
    carbs: float = Field(..., ge=0, description="Carbohydrates in grams")
    fat: float = Field(..., ge=0, description="Fat in grams")


class FoodItemCreate(FoodItemBase):
    pass


class FoodItemOut(FoodItemBase):
    id: uuid.UUID
    diet_log_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# --- Diet Log Schemas ---
class DietLogBase(BaseModel):
    raw_text: str = Field(..., description="Natural language log of what was eaten")
    log_date: date = Field(default_factory=date.today)


class DietLogCreate(DietLogBase):
    # When creating directly, these can be supplied or calculated on the server
    total_calories: float = 0.0
    total_protein: float = 0.0
    total_carbs: float = 0.0
    total_fat: float = 0.0
    food_items: List[FoodItemCreate] = []


class DietLogOut(DietLogBase):
    id: uuid.UUID
    user_id: uuid.UUID
    total_calories: float
    total_protein: float
    total_carbs: float
    total_fat: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DietLogDetails(DietLogOut):
    food_items: List[FoodItemOut] = []


# --- NLP Analysis Schemas ---
class AnalyzeRequest(BaseModel):
    text: str = Field(..., description="Natural language description of food consumed", min_length=3)
    log_date: Optional[date] = Field(None, description="Target date for logging")


class DietAnalysisOutput(BaseModel):
    strengths: List[str] = Field(..., description="Observed strengths in the daily diet log")
    weaknesses: List[str] = Field(..., description="Observed weaknesses or areas for improvement in the daily diet log")
    protein_assessment: str = Field(..., description="Qualitative protein intake assessment")
    calorie_assessment: str = Field(..., description="Qualitative calorie intake assessment")
    micronutrient_concerns: List[str] = Field(..., description="Potential micronutrient deficiencies or excesses")
    personalized_recommendations: List[str] = Field(..., description="Actionable personalized nutrition advice")


class AnalyzeResponse(BaseModel):
    total_calories: float = Field(..., description="Sum of calories for all parsed foods (kcal)")
    total_protein: float = Field(..., description="Sum of protein (g)")
    total_carbs: float = Field(..., description="Sum of carbohydrates (g)")
    total_fat: float = Field(..., description="Sum of fat (g)")
    total_fiber: float = Field(default=0.0, description="Sum of fiber (g)")
    total_sugar: float = Field(default=0.0, description="Sum of sugar (g)")
    total_sodium: float = Field(default=0.0, description="Sum of sodium (mg)")
    food_items: List[FoodItemCreate] = Field(..., description="Parsed individual food items")
    analysis: DietAnalysisOutput = Field(..., description="AI generated diet analysis and recommendations")



# --- Aggregation Summary Schemas ---
class MacroSummary(BaseModel):
    calories: float = 0.0
    protein: float = 0.0
    carbs: float = 0.0
    fat: float = 0.0


class DaySummary(BaseModel):
    log_date: date
    totals: MacroSummary


class NutritionSummary(BaseModel):
    start_date: date
    end_date: date
    daily_logs: List[DaySummary]
    average_daily_intake: MacroSummary
    daily_calorie_target: int


# --- NLP Food Extraction Schemas ---
class ExtractFoodsRequest(BaseModel):
    text: str = Field(..., description="Natural language description of food consumed")


class ExtractedFoodItem(BaseModel):
    food: str = Field(..., description="Lemmatized name of the food item")
    quantity: Union[int, float, str] = Field(..., description="Quantity/volume/unit of the food item")


# --- Food Database Schemas ---
class FoodCreate(BaseModel):
    food_name: str = Field(..., min_length=1, max_length=255, description="Unique name of the food item")
    serving_size: str = Field(..., min_length=1, max_length=100, description="Standard serving size (e.g., 100g, 1 medium)")
    calories: float = Field(..., ge=0, description="Energy in kcal")
    protein: float = Field(..., ge=0, description="Protein in grams")
    carbs: float = Field(..., ge=0, description="Carbohydrates in grams")
    fat: float = Field(..., ge=0, description="Fat in grams")
    fiber: float = Field(default=0.0, ge=0, description="Fiber in grams")
    sugar: float = Field(default=0.0, ge=0, description="Sugar in grams")
    sodium: float = Field(default=0.0, ge=0, description="Sodium in milligrams (mg)")


class FoodOut(BaseModel):
    id: uuid.UUID
    food_name: str
    serving_size: str
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: float
    sugar: float
    sodium: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FoodMatchItem(BaseModel):
    food: FoodOut
    score: float = Field(..., description="Fuzzy match similarity score from 0.0 to 100.0")


# --- Phase 7 NLP Extraction Schemas ---
class FoodExtractRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        description="Natural language description of food consumed (e.g. 'I ate 2 eggs and 250ml milk')",
        json_schema_extra={"example": {"text": "I ate 2 eggs and 250ml milk"}}
    )


class ExtractedFoodDetail(BaseModel):
    food: str = Field(..., description="Normalized, lemmatized name of the food item")
    quantity: Union[int, float] = Field(..., description="Numeric quantity extracted")
    unit: str = Field(..., description="Unit of measurement (e.g. 'count', 'ml', 'g', 'bowl')")


class FoodExtractResponse(BaseModel):
    foods: List[ExtractedFoodDetail] = Field(..., description="List of extracted food details")


# --- Phase 8 Nutrition Calculation Schemas ---
class CalculatedFoodItemRequest(BaseModel):
    food: str = Field(..., min_length=1, description="Name of the food item")
    quantity: float = Field(..., gt=0, description="Quantity consumed")
    unit: str = Field(..., min_length=1, description="Unit of measurement (e.g. count, ml, g, bowl)")


class NutritionCalculateRequest(BaseModel):
    foods: List[CalculatedFoodItemRequest] = Field(
        ...,
        min_length=1,
        description="List of food items to calculate nutrition for"
    )


class CalculatedFoodItemDetail(BaseModel):
    food: str = Field(..., description="Original food name query")
    quantity: float = Field(..., description="Quantity consumed")
    unit: str = Field(..., description="Unit of measurement")
    matched_food: Optional[str] = Field(None, description="Matched database food name")
    calories: float = Field(..., description="Scaled calories (kcal)")
    protein: float = Field(..., description="Scaled protein (g)")
    carbs: float = Field(..., description="Scaled carbohydrates (g)")
    fat: float = Field(..., description="Scaled fat (g)")
    fiber: float = Field(..., description="Scaled fiber (g)")
    sugar: float = Field(..., description="Scaled sugar (g)")
    sodium: float = Field(..., description="Scaled sodium (mg)")


class NutritionTotals(BaseModel):
    calories: float = Field(..., description="Aggregated calories (kcal)")
    protein: float = Field(..., description="Aggregated protein (g)")
    carbs: float = Field(..., description="Aggregated carbohydrates (g)")
    fat: float = Field(..., description="Aggregated fat (g)")
    fiber: float = Field(..., description="Aggregated fiber (g)")
    sugar: float = Field(..., description="Aggregated sugar (g)")
    sodium: float = Field(..., description="Aggregated sodium (mg)")


class NutritionCalculateResponse(BaseModel):
    foods: List[CalculatedFoodItemDetail] = Field(..., description="List of calculated individual food items")
    totals: NutritionTotals = Field(..., description="Aggregated nutritional totals")


class MealTimeClassifyResponse(BaseModel):
    morning: List[str] = Field(default_factory=list, description="Morning food items")
    afternoon: List[str] = Field(default_factory=list, description="Afternoon food items")
    evening: List[str] = Field(default_factory=list, description="Evening food items")
    night: List[str] = Field(default_factory=list, description="Night food items")



