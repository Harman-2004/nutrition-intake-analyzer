import os
import json
import logging
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from app.schemas.nutrition import MealTimeClassifyResponse

logger = logging.getLogger(__name__)

# List of common food nouns for fallback regex matching
FOOD_NOUNS = [
    "chicken curry", "chicken breast", "mixed green salad", "whole wheat toast", "scrambled egg",
    "boiled egg", "yellow dal", "vegetable curry", "green salad", "brown rice", "white rice",
    "egg", "eggs", "toast", "oatmeal", "milk", "banana", "bananas", "coffee", "tea", "chicken",
    "salad", "rice", "apple", "apples", "salmon", "avocado", "avocados", "chapati", "chapatis",
    "dal", "curry", "curries", "bread", "cereal", "juice", "steak", "fish", "soup", "sandwich",
    "sandwiches", "burger", "burgers", "pasta", "cheese", "yogurt", "smoothie", "cookie", "cookies",
    "biscuit", "biscuits", "nuts", "seeds", "chips", "cracker", "crackers", "fruit", "fruits", "veggies"
]

CONTAINERS = [
    "glass of", "glasses of", "cup of", "cups of", "bowl of", "bowls of", "plate of", "plates of",
    "slice of", "slices of", "serving of", "servings of", "piece of", "pieces of", "packet of",
    "packets of", "bottle of", "bottles of", "can of", "cans of", "handful of", "handfuls of"
]

ADJECTIVES = [
    "boiled", "cooked", "fried", "scrambled", "baked", "grilled", "roasted", "toasted",
    "raw", "fresh", "large", "medium", "small", "semi-skimmed", "black", "whole wheat",
    "brown", "yellow", "mixed green", "green", "red", "white"
]

TIME_KEYWORDS = {
    "morning": ["morning", "breakfast", "early morning", "woke up", "am", "brunch"],
    "afternoon": ["lunch", "midday", "noon", "afternoon", "12pm"],
    "evening": ["evening", "snacks", "snack", "tea time", "tea", "evening snack", "5-7pm", "5pm", "6pm", "7pm"],
    "night": ["dinner", "late eating", "night", "supper", "bedtime", "at night", "9pm", "10pm", "8pm"]
}

INFERENCE_MAPPING = {
    # Morning
    "egg": "morning", "eggs": "morning", "toast": "morning", "oatmeal": "morning",
    "cereal": "morning", "pancake": "morning", "waffle": "morning", "coffee": "morning",
    "juice": "morning", "yogurt": "morning", "fruit": "morning", "fruits": "morning",
    "banana": "morning", "bananas": "morning", "apple": "morning", "apples": "morning",
    # Afternoon
    "sandwich": "afternoon", "sandwiches": "afternoon", "salad": "afternoon",
    "wrap": "afternoon", "burger": "afternoon", "burgers": "afternoon",
    "rice": "afternoon", "dal": "afternoon", "chapati": "afternoon", "chapatis": "afternoon",
    # Evening
    "snack": "evening", "tea": "evening", "cookie": "evening", "cookies": "evening",
    "biscuit": "evening", "biscuits": "evening", "nuts": "evening", "seeds": "evening",
    "chips": "evening", "cracker": "evening", "crackers": "evening", "smoothie": "evening",
    # Night
    "dinner": "night", "steak": "night", "salmon": "night", "fish": "night",
    "pasta": "night", "chicken": "night", "meat": "night", "pizza": "night"
}


class MealTimeClassifierSchema(BaseModel):
    morning: List[str] = Field(default_factory=list, description="Morning food items")
    afternoon: List[str] = Field(default_factory=list, description="Afternoon food items")
    evening: List[str] = Field(default_factory=list, description="Evening food items")
    night: List[str] = Field(default_factory=list, description="Night food items")


class MealTimeClassifierService:
    @staticmethod
    async def classify_meal_times(text: str) -> MealTimeClassifyResponse:
        """
        Classifies food items into time-based meal categories (morning, afternoon, evening, night).
        Uses Gemini API when key is present, otherwise falls back to custom NLP logic.
        """
        gemini_api_key = os.getenv("GEMINI_API_KEY")

        if not gemini_api_key:
            logger.warning("GEMINI_API_KEY not found in environment. Using rule-based fallback classification.")
            return MealTimeClassifierService._classify_fallback(text)

        try:
            client = genai.Client(api_key=gemini_api_key)

            prompt = f"""
            You are a nutrition log parser. Your task is to extract food items from the user's natural language input
            and correctly assign them to one of these meal time categories:
            - "morning" (breakfast, early morning, waking up, am)
            - "afternoon" (lunch, noon, midday)
            - "evening" (snacks, tea time, 5-7pm)
            - "night" (dinner, late eating, at night)

            Input Text: "{text}"

            Rules:
            1. Use context clues like words: morning, noon, lunch, evening, dinner, night.
            2. If time is not explicitly mentioned, infer based on food type and common eating patterns (e.g. oatmeal/eggs -> morning; sandwich/salad -> afternoon; cookies/tea -> evening; steak/pasta -> night).
            3. Do not miss multiple meals in a single sentence.
            4. Split compound items correctly (e.g., "eggs and milk" -> ["eggs", "milk"]).
            5. Return strictly the JSON object matching the schema. No markdown formatting.
            """

            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MealTimeClassifierSchema,
                temperature=0.1
            )

            response = client.models.generate_content(
                model='gemini-1.5-flash',
                contents=prompt,
                config=config
            )

            data = json.loads(response.text)
            return MealTimeClassifyResponse(
                morning=data.get("morning", []),
                afternoon=data.get("afternoon", []),
                evening=data.get("evening", []),
                night=data.get("night", [])
            )

        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}. Falling back to rule-based classification.")
            return MealTimeClassifierService._classify_fallback(text)

    @staticmethod
    def _detect_explicit_time(text: str) -> Optional[str]:
        text_lower = text.lower()
        for meal, keywords in TIME_KEYWORDS.items():
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                    return meal
        return None

    @staticmethod
    def _infer_meal_time(food_name: str) -> str:
        food_words = re.findall(r"\b\w+\b", food_name.lower())
        for kw, meal in INFERENCE_MAPPING.items():
            if kw in food_words:
                return meal
        return "morning"

    @staticmethod
    def _extract_food_phrases(segment: str) -> List[str]:
        segment_lower = segment.lower()
        sorted_nouns = sorted(FOOD_NOUNS, key=len, reverse=True)
        
        matches = []
        matched_indices = set()
        
        for noun in sorted_nouns:
            pattern = rf"\b{re.escape(noun)}\b"
            for m in re.finditer(pattern, segment_lower):
                start, end = m.span()
                if any(idx in matched_indices for idx in range(start, end)):
                    continue
                matches.append((start, end, noun))
                for idx in range(start, end):
                    matched_indices.add(idx)
                    
        matches.sort(key=lambda x: x[0])
        extracted = []
        
        for start, end, noun in matches:
            prefix = segment[:start].strip()
            prefix_words = prefix.split()
            desc_words = [segment[start:end]]
            
            i = len(prefix_words) - 1
            while i >= 0:
                word = prefix_words[i].lower().strip(",.;:?!()")
                is_valid = False
                
                # Check for container phrases with "of"
                if word == "of" and i > 0:
                    prev_word = prefix_words[i-1].lower().strip(",.;:?!()")
                    container_phrase = f"{prev_word} of"
                    if container_phrase in [c.lower() for c in CONTAINERS]:
                        desc_words.insert(0, f"{prefix_words[i-1]} {prefix_words[i]}")
                        i -= 2
                        continue
                        
                # Check other adjectives, containers, numbers
                if word in ADJECTIVES:
                    is_valid = True
                elif word in [c.replace(" of", "").lower() for c in CONTAINERS]:
                    is_valid = True
                elif word in ["one", "two", "three", "four", "five", "six"]:
                    is_valid = True
                elif word in ["a", "an", "some"]:
                    is_valid = True
                elif re.match(r"^\d+(?:\.\d+)?$", word):
                    is_valid = True
                elif re.match(r"^\d+\s+\d+/\d+$", word) or re.match(r"^\d+/\d+$", word):
                    is_valid = True
                    
                if is_valid:
                    desc_words.insert(0, prefix_words[i])
                    i -= 1
                else:
                    break
                    
            phrase = " ".join(desc_words).strip()
            phrase_lower = phrase.lower()
            if phrase_lower.startswith("a "):
                phrase = phrase[2:]
            elif phrase_lower.startswith("an "):
                phrase = phrase[3:]
            elif phrase_lower.startswith("some "):
                phrase = phrase[5:]
                
            extracted.append(phrase.strip())
            
        return extracted

    @staticmethod
    def _classify_fallback(text: str) -> MealTimeClassifyResponse:
        # Split on transitional connectives/punctuation
        major_transitions = r'(?:\band\s+later\b|\blater\b|\bthen\b|\bafter\s+that\b|\band\s+then\b|\bfollowed\s+by\b|[\.\;\n])'
        clauses = re.split(major_transitions, text, flags=re.IGNORECASE)
        
        result = {
            "morning": [],
            "afternoon": [],
            "evening": [],
            "night": []
        }
        
        current_time = "morning"
        
        for clause in clauses:
            clause = clause.strip()
            if not clause:
                continue
                
            explicit_time = MealTimeClassifierService._detect_explicit_time(clause)
            if explicit_time:
                current_time = explicit_time
                
            foods = MealTimeClassifierService._extract_food_phrases(clause)
            for food in foods:
                if explicit_time:
                    assigned_time = explicit_time
                else:
                    assigned_time = MealTimeClassifierService._infer_meal_time(food)
                    
                result[assigned_time].append(food)
                
        # Clean duplicates preserving order
        for key in result:
            seen = set()
            cleaned = []
            for item in result[key]:
                if item and item.lower() not in seen:
                    seen.add(item.lower())
                    cleaned.append(item)
            result[key] = cleaned
            
        return MealTimeClassifyResponse(
            morning=result["morning"],
            afternoon=result["afternoon"],
            evening=result["evening"],
            night=result["night"]
        )
