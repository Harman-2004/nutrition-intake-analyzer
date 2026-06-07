import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.spacy_extractor import SpacyExtractorService

client = TestClient(app)

def test_spacy_extractor_service_basic():
    """
    Test extraction of foods, quantities, and units from standard logs.
    """
    text = """Today I ate:
    2 eggs
    1 banana
    250ml milk
    2 chapati
    1 bowl dal"""
    
    results = SpacyExtractorService.extract_foods(text)
    
    assert len(results) >= 5
    
    # Verify eggs
    egg_match = next((item for item in results if item.food == "egg"), None)
    assert egg_match is not None
    assert egg_match.quantity == 2
    assert egg_match.unit == "count"
    
    # Verify banana
    banana_match = next((item for item in results if item.food == "banana"), None)
    assert banana_match is not None
    assert banana_match.quantity == 1
    assert banana_match.unit == "count"
    
    # Verify milk
    milk_match = next((item for item in results if item.food == "milk"), None)
    assert milk_match is not None
    assert milk_match.quantity == 250
    assert milk_match.unit == "ml"
    
    # Verify chapati
    chapati_match = next((item for item in results if item.food == "chapati"), None)
    assert chapati_match is not None
    assert chapati_match.quantity == 2
    assert chapati_match.unit == "count"
    
    # Verify dal
    dal_match = next((item for item in results if item.food == "dal"), None)
    assert dal_match is not None
    assert dal_match.quantity == 1
    assert dal_match.unit == "bowl"


def test_spacy_extractor_service_modifiers_and_complex_inputs():
    """
    Test that modifiers (like boiled) and complex food names (like chicken breast) are handled.
    """
    text = "I had 2 boiled eggs and 200g chicken breast"
    results = SpacyExtractorService.extract_foods(text)
    
    assert len(results) == 2
    
    # Verify boiled egg
    boiled_egg_match = next((item for item in results if item.food == "boiled egg"), None)
    assert boiled_egg_match is not None
    assert boiled_egg_match.quantity == 2
    assert boiled_egg_match.unit == "count"
    
    # Verify chicken breast
    chicken_breast_match = next((item for item in results if item.food == "chicken breast"), None)
    assert chicken_breast_match is not None
    assert chicken_breast_match.quantity == 200
    assert chicken_breast_match.unit == "g"


def test_spacy_extractor_service_fractions_and_decimals():
    """
    Test extraction using fractions and decimal numbers.
    """
    text = "I ate 1.5 cups rice and 1 1/2 plates paneer"
    results = SpacyExtractorService.extract_foods(text)
    
    assert len(results) == 2
    
    # Verify rice
    rice_match = next((item for item in results if item.food == "rice"), None)
    assert rice_match is not None
    assert rice_match.quantity == 1.5
    assert rice_match.unit == "cup"
    
    # Verify paneer
    paneer_match = next((item for item in results if item.food == "paneer"), None)
    assert paneer_match is not None
    assert paneer_match.quantity == 1.5
    assert paneer_match.unit == "plate"


def test_api_extract_endpoint_success():
    """
    Test the POST /foods/extract endpoint with a valid payload.
    """
    payload = {
        "text": "I ate 2 eggs, 1 banana, 250ml milk and 2 chapatis"
    }
    response = client.post("/foods/extract", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    foods = data["foods"]
    assert len(foods) == 4
    
    assert foods[0]["food"] == "egg"
    assert foods[0]["quantity"] == 2
    assert foods[0]["unit"] == "count"
    
    assert foods[1]["food"] == "banana"
    assert foods[1]["quantity"] == 1
    assert foods[1]["unit"] == "count"
    
    assert foods[2]["food"] == "milk"
    assert foods[2]["quantity"] == 250
    assert foods[2]["unit"] == "ml"

    assert foods[3]["food"] == "chapati"
    assert foods[3]["quantity"] == 2
    assert foods[3]["unit"] == "count"



def test_api_extract_endpoint_validation_error():
    """
    Test that the POST /foods/extract endpoint returns a 422 validation error
    when the text payload is empty or too short.
    """
    payload = {
        "text": ""
    }
    response = client.post("/foods/extract", json=payload)
    assert response.status_code == 422


def test_spacy_extractor_fallback_and_plural_rotis():
    """
    Test extraction of foods without explicit numbers (fallback matching)
    and singularization of terms like rotis, pohas, teas.
    """
    text = "For breakfast I ate poha and drank tea, then at lunch I had 2 rotis with dal and a small salad."
    results = SpacyExtractorService.extract_foods(text)
    
    roti_match = next((item for item in results if item.food == "roti"), None)
    assert roti_match is not None
    assert roti_match.quantity == 2
    
    poha_match = next((item for item in results if item.food == "poha"), None)
    assert poha_match is not None
    assert poha_match.quantity == 1.0
    
    tea_match = next((item for item in results if item.food == "tea"), None)
    assert tea_match is not None
    assert tea_match.quantity == 1.0
    
    dal_match = next((item for item in results if item.food == "dal"), None)
    assert dal_match is not None
    assert dal_match.quantity == 1.0
    
    salad_match = next((item for item in results if item.food == "salad"), None)
    assert salad_match is not None
    assert salad_match.quantity == 1.0
