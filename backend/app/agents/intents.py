import re

VEHICLE_ALIASES = {
    "alcazar": ["alcazar"], "creta": ["creta"], "i20": ["i20", "i 20"], "aura": ["aura"],
    "venue": ["venue"], "verna": ["verna"], "exter": ["exter"], "tucson": ["tucson"],
    "grand i10 nios": ["grand i10 nios", "i10 nios"], "ioniq 5": ["ioniq 5"],
}

def classify_intent(query: str) -> str:
    q = query.lower()
    if any(word in q for word in ["recommend", "should i choose", "which car", "which vehicle", "suitable for", "best for me", "my budget", "what should i buy"]):
        return "VEHICLE_RECOMMENDATION"
    if re.search(r"\b(or|which)\b", q) and len(extract_vehicle_names(query)) >= 2:
        return "VEHICLE_RECOMMENDATION"
    if any(word in q for word in ["variant", "variants", "signature", "prestige", "platinum", "executive", "trim"]):
        return "VARIANT_COMPARISON" if any(word in q for word in ["compare", "difference", "vs", "versus", "variant"]) else "VEHICLE_SPECIFICATIONS"
    if re.search(r"\b(vs\.?|versus|compare|comparison|difference between)\b", q):
        return "VEHICLE_COMPARISON"
    if any(word in q for word in ["features", "feature list", "what does", "equipment"]):
        return "VEHICLE_FEATURES"
    if any(word in q for word in ["specification", "engine", "displacement", "torque", "power", "ground clearance", "dimensions", "mileage"]):
        return "VEHICLE_SPECIFICATIONS"
    return "GENERAL_AUTOMOTIVE_QUERY"

def extract_vehicle_names(query: str) -> list[str]:
    q = query.lower()
    found = []
    for canonical, aliases in VEHICLE_ALIASES.items():
        if any(re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", q) for alias in aliases):
            found.append(canonical.title() if canonical != "i20" else "i20")
    return found
