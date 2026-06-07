import os
import json
import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from app.schemas.nutrition import (
    ExtractedFoodDetail,
    NutritionTotals,
    DietAnalysisOutput
)

logger = logging.getLogger(__name__)

class DietAnalysisOutputSchema(BaseModel):
    strengths: List[str] = Field(..., description="List of positive dietary aspects observed")
    weaknesses: List[str] = Field(..., description="List of dietary weaknesses or gaps observed")
    protein_assessment: str = Field(..., description="Assessment of the protein intake amount and quality")
    calorie_assessment: str = Field(..., description="Assessment of the total calorie intake")
    micronutrient_concerns: List[str] = Field(..., description="Potential vitamin or mineral concerns")
    personalized_recommendations: List[str] = Field(..., description="Actionable recommendations to improve diet")

class DietAnalysisService:
    @staticmethod
    async def analyze_diet(
        raw_text: str,
        foods: List[ExtractedFoodDetail],
        totals: NutritionTotals
    ) -> DietAnalysisOutput:
        """
        Generates nutritional analysis and personalized recommendations using Gemini.
        Supports structured JSON output.
        """
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        
        # Fallback Mock logic for test environments or when API key is not supplied
        if not gemini_api_key:
            logger.warning("GEMINI_API_KEY not found in environment. Returning mock diet analysis.")
            return DietAnalysisService._generate_mock_analysis(raw_text, foods, totals)
            
        try:
            client = genai.Client(api_key=gemini_api_key)
            
            # Format food list for prompt
            food_list_str = "\n".join([
                f"- {f.food}: {f.quantity} {f.unit}" for f in foods
            ])
            
            prompt = f"""
            You are an expert clinical dietitian and nutritionist.
            Analyze the following user's diet log:
            Raw Log: "{raw_text}"

            We have extracted the following food items and scaled their nutritional values against our database:
            Extracted Foods:
            {food_list_str}

            Total Nutritional Intake for this log:
            Calories: {totals.calories} kcal
            Protein: {totals.protein} g
            Carbohydrates: {totals.carbs} g
            Fat: {totals.fat} g
            Fiber: {totals.fiber} g
            Sugar: {totals.sugar} g
            Sodium: {totals.sodium} mg

            Analyze this diet log and generate structured insights.
            """
            
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=DietAnalysisOutputSchema,
                temperature=0.2
            )
            
            # Call Gemini
            response = client.models.generate_content(
                model='gemini-1.5-flash',
                contents=prompt,
                config=config
            )
            
            # Parse the JSON response
            data = json.loads(response.text)
            
            return DietAnalysisOutput(
                strengths=data.get("strengths", []),
                weaknesses=data.get("weaknesses", []),
                protein_assessment=data.get("protein_assessment", "Sufficient protein intake."),
                calorie_assessment=data.get("calorie_assessment", "Calorie intake is appropriate."),
                micronutrient_concerns=data.get("micronutrient_concerns", []),
                personalized_recommendations=data.get("personalized_recommendations", [])
            )
            
        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}. Falling back to mock analysis.")
            return DietAnalysisService._generate_mock_analysis(raw_text, foods, totals)

    @staticmethod
    def _generate_mock_analysis(
        raw_text: str,
        foods: List[ExtractedFoodDetail],
        totals: NutritionTotals
    ) -> DietAnalysisOutput:
        """
        Generates standard mock analysis to serve as a reliable fallback.
        """
        strengths = ["Includes key whole food items."]
        weaknesses = []
        protein_status = "Protein intake is moderate."
        calorie_status = f"Calories are at {totals.calories} kcal."
        micro_concerns = []
        recommendations = ["Continue logging meals to identify long-term patterns."]
        
        # Simple rule-based logic to make mock sensible
        if totals.protein > 50:
            strengths.append("High protein intake.")
            protein_status = "Excellent protein intake supporting muscle maintenance."
        elif totals.protein < 20:
            weaknesses.append("Low protein intake.")
            protein_status = "Protein intake is deficient. Consider adding eggs, lentils, or lean meats."
            
        if totals.calories > 2000:
            weaknesses.append("High calorie density.")
            calorie_status = "Calorie intake is high, suitable for weight gain or high activity levels."
        elif totals.calories < 1200:
            weaknesses.append("Very low calorie intake.")
            calorie_status = "Calorie intake is very low, which might be unsustainable."
            
        if totals.sodium > 1500:
            weaknesses.append("High sodium level.")
            micro_concerns.append("Sodium intake is elevated. Restrict added salt and processed items.")
            
        if totals.fiber < 10:
            weaknesses.append("Low dietary fiber.")
            recommendations.append("Increase fiber intake by adding whole grains, oats, or vegetables.")
            
        return DietAnalysisOutput(
            strengths=strengths,
            weaknesses=weaknesses,
            protein_assessment=protein_status,
            calorie_assessment=calorie_status,
            micronutrient_concerns=micro_concerns,
            personalized_recommendations=recommendations
        )
