from app.agents.intents import classify_intent, extract_vehicle_names

def test_intent_comparison():
    assert classify_intent("Compare Hyundai Alcazar and Creta") == "VEHICLE_COMPARISON"

def test_intent_recommendation():
    assert classify_intent("Should I choose i20 or Aura for city driving?") == "VEHICLE_RECOMMENDATION"

def test_intent_variant():
    assert classify_intent("Compare Alcazar variants") == "VARIANT_COMPARISON"

def test_vehicle_extraction():
    assert extract_vehicle_names("Compare Hyundai Alcazar with Creta") == ["Alcazar", "Creta"]
    assert extract_vehicle_names("i20 vs Aura") == ["i20", "Aura"]


def test_short_vehicle_choice_is_recommendation():
    assert classify_intent("i20 or Aura?") == "VEHICLE_RECOMMENDATION"
