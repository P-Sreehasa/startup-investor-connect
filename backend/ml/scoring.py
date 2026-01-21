import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from .embeddings import embed

def similarity(a, b):
    if not a or not b:
        return 0
    v1 = embed(a)
    v2 = embed(b)
    return float(cosine_similarity([v1], [v2])[0][0])

def score_match(startup, investor):
    score = 0
    weights = {
        "sector": 0.20,
        "business_model": 0.10,
        "stage": 0.10,
        "funding": 0.20,
        "risk": 0.05,
        "text_similarity": 0.35
    }

    # Sector match (string compare)
    if startup["sector"].lower() in investor["preferred_sectors"].lower():
        score += weights["sector"] * 100

    # Business model match
    if startup["business_model"].lower() in investor["business_model_preference"].lower():
        score += weights["business_model"] * 100

    # Stage match
    if startup["funding_stage"].lower() in investor["stage_preference"].lower():
        score += weights["stage"] * 100

    # Funding match
    needed = startup["funding_needed"]
    if investor["investment_min"] <= needed <= investor["investment_max"]:
        score += weights["funding"] * 100

    # Risk alignment (simple match)
    if investor["risk_tolerance"] == "High" and startup["growth_rate"] >= 10:
        score += weights["risk"] * 100

    # Pitch ↔ Thesis semantic similarity
    text_sim = similarity(startup["pitch_text"], investor["investment_thesis"])
    score += text_sim * weights["text_similarity"] * 100

    return min(score, 100)
