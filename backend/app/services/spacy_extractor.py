import re
import spacy
from typing import List, Dict, Any, Union
from app.schemas.nutrition import ExtractedFoodDetail

# Initialize spaCy model with a robust fallback
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # If the model is not found, download it
    import subprocess
    import sys
    subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)
    nlp = spacy.load("en_core_web_sm")

# Regex to match quantities (numbers, decimals, fractions) and units
QUANTITY_RE = re.compile(
    r'\b(?P<number>\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)\s*(?P<unit>ml|g|oz|cups?|slices?|tbsps?|tsps?|pieces?|cans?|bottles?|l|kg|grams?|milliliters?|units?|tbsp|tsp|bowls?|glasses?|plates?|packets?|servings?|handfuls?)?\b',
    re.IGNORECASE
)

# Common words to exclude from food names
EXCLUDED_NOUNS = {
    "today", "yesterday", "tomorrow", "morning", "afternoon", "evening", "night",
    "day", "week", "month", "year", "time", "date", "breakfast", "lunch", "dinner",
    "snack", "meal", "food", "intake", "diet", "gram", "ml", "cup", "slice", "piece",
    "portion", "serving", "glass", "bottle", "can", "plate", "bowl", "spoon",
    "teaspoon", "tablespoon", "liter", "ounce", "oz", "kg", "kilogram", "pm", "am", "o'clock"
}

# Unit normalization mapping
UNIT_NORMALIZATION = {
    "ml": "ml",
    "milliliter": "ml",
    "milliliters": "ml",
    "g": "g",
    "gram": "g",
    "grams": "g",
    "oz": "oz",
    "ounce": "oz",
    "ounces": "oz",
    "cup": "cup",
    "cups": "cup",
    "bowl": "bowl",
    "bowls": "bowl",
    "slice": "slice",
    "slices": "slice",
    "piece": "piece",
    "pieces": "piece",
    "glass": "glass",
    "glasses": "glass",
    "plate": "plate",
    "plates": "plate",
    "can": "can",
    "cans": "can",
    "bottle": "bottle",
    "bottles": "bottle",
    "tbsp": "tbsp",
    "tablespoon": "tbsp",
    "tablespoons": "tbsp",
    "tsp": "tsp",
    "teaspoon": "tsp",
    "teaspoons": "tsp",
    "l": "l",
    "liter": "l",
    "liters": "l",
    "litre": "l",
    "litres": "l",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "packet": "packet",
    "packets": "packet",
    "serving": "serving",
    "servings": "serving",
    "handful": "handful",
    "handfuls": "handful",
    "unit": "unit",
    "units": "unit"
}

def parse_number(num_str: str) -> Union[int, float]:
    """
    Parses a string representing a number, decimal, or fraction into an int or float.
    """
    num_str = num_str.strip()
    
    # Handle mixed fractions like "1 1/2"
    if ' ' in num_str:
        parts = num_str.split()
        if len(parts) == 2:
            try:
                whole = float(parts[0])
                frac_parts = parts[1].split('/')
                if len(frac_parts) == 2:
                    frac = float(frac_parts[0]) / float(frac_parts[1])
                    val = whole + frac
                    if val.is_integer():
                        return int(val)
                    return val
            except ValueError:
                pass
    # Handle plain fractions like "1/2"
    elif '/' in num_str:
        parts = num_str.split('/')
        if len(parts) == 2:
            try:
                val = float(parts[0]) / float(parts[1])
                if val.is_integer():
                    return int(val)
                return val
            except ValueError:
                pass
                
    # Handle decimals or integers
    try:
        val = float(num_str)
        if val.is_integer():
            return int(val)
        return val
    except ValueError:
        return 0

def clean_food_segment(segment: str) -> str:
    """
    Removes leading/trailing punctuation and conjunctions from food name segments.
    """
    # Remove leading prepositions, conjunctions, punctuation
    pattern = r'^\s*(?:of|and|with|for|at|in|on|,|:|;|\-)\s*'
    segment = re.sub(pattern, '', segment, flags=re.IGNORECASE)
    
    # Remove trailing conjunctions/punctuation/etc.
    pattern_end = r'\s*(?:of|and|with|for|at|in|on|,|:|;|\-)\s*$'
    segment = re.sub(pattern_end, '', segment, flags=re.IGNORECASE)
    
    return segment.strip()

def extract_food_name_from_segment(segment: str) -> str:
    """
    Uses spaCy to extract a lemmatized and normalized food name from a text segment.
    """
    segment = clean_food_segment(segment)
    if not segment:
        return ""
        
    doc = nlp(segment)
    food_tokens = []
    
    # Allowed verbal participle modifiers for food preparation
    allowed_verbs = {
        "boiled", "cooked", "fried", "scrambled", "baked", "grilled",
        "roasted", "mashed", "steamed", "toasted", "poached", "raw"
    }
    
    for token in doc:
        token_text_lower = token.text.lower()
        token_pos = token.pos_
        
        # Stop at boundaries like prepositions, conjunctions, punctuation, pronouns
        if token_pos in ("ADP", "CCONJ", "SCONJ", "PUNCT", "PRON", "DET", "AUX"):
            break
            
        # Stop at non-preparation verbs
        if token_pos == "VERB" and token_text_lower not in allowed_verbs:
            break
            
        # Allow nouns, proper nouns, adjectives, or allowed participle verbs
        if token_pos in ("NOUN", "PROPN", "ADJ") or (token_pos == "VERB" and token_text_lower in allowed_verbs):
            if token.lemma_.lower() not in EXCLUDED_NOUNS and token_text_lower not in EXCLUDED_NOUNS:
                food_tokens.append(token)
        else:
            break
            
    if not food_tokens:
        return ""
        
    # Custom food singularization mappings for words spaCy might miss
    CUSTOM_SINGULAR_MAPPING = {
        "chapatis": "chapati",
        "bananas": "banana",
        "eggs": "egg",
        "paneers": "paneer",
        "dals": "dal",
        "rotis": "roti",
        "pohas": "poha",
        "teas": "tea",
    }

    # Assemble: lemmatize nouns, keep exact text for adjectives/participles
    food_parts = []
    for t in food_tokens:
        if t.pos_ in ("NOUN", "PROPN"):
            food_parts.append(t.lemma_.lower())
        else:
            food_parts.append(t.text.lower())
            
    food_name = " ".join(food_parts).strip()
    words = food_name.split()
    normalized_words = [CUSTOM_SINGULAR_MAPPING.get(word, word) for word in words]
    return " ".join(normalized_words)


class SpacyExtractorService:
    @staticmethod
    def extract_foods(text: str) -> List[ExtractedFoodDetail]:
        """
        Extracts food names, quantities, and units from natural language text.
        """
        if not text or not text.strip():
            return []
            
        extracted_items = []
        
        # Process line by line to maintain structure and isolate quantity association
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Find all quantity patterns in the current line
            matches = list(QUANTITY_RE.finditer(line))
            for idx, match in enumerate(matches):
                qty_str = match.group("number")
                unit_raw = match.group("unit")
                
                # Parse number
                quantity = parse_number(qty_str)
                
                # Normalize unit (default to 'count' if no unit match)
                if unit_raw:
                    unit = UNIT_NORMALIZATION.get(unit_raw.lower(), unit_raw.lower())
                else:
                    unit = "count"
                    
                # Determine text segment containing the food name
                start_pos = match.end()
                end_pos = matches[idx + 1].start() if idx + 1 < len(matches) else len(line)
                
                food_segment = line[start_pos:end_pos]
                food_name = extract_food_name_from_segment(food_segment)
                
                # Validate food name (must not be empty)
                if food_name:
                    extracted_items.append(
                        ExtractedFoodDetail(
                            food=food_name,
                            quantity=quantity,
                            unit=unit
                        )
                    )
                    
        # 2. Keyword fallback extraction (for foods without explicit numbers)
        from app.services.ai_parser import MOCK_FOOD_DATABASE
        
        known_keywords = sorted(MOCK_FOOD_DATABASE.keys(), key=len, reverse=True)
        lower_text = text.lower()
        
        for keyword in known_keywords:
            # Check if this keyword is already in the extracted food names
            already_extracted = False
            for item in extracted_items:
                if keyword in item.food.lower() or item.food.lower() in keyword:
                    already_extracted = True
                    break
            
            if already_extracted:
                continue
                
            # Search with word boundaries
            pattern = rf"\b{keyword}s?\b"
            if re.search(pattern, lower_text):
                food_def = MOCK_FOOD_DATABASE[keyword]
                extracted_items.append(
                    ExtractedFoodDetail(
                        food=keyword,
                        quantity=1.0,
                        unit=food_def.get("unit", "count")
                    )
                )
                    
        return extracted_items
