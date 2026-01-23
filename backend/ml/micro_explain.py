REASON_LABELS = {
    "sector_fit": "Sector match",
    "funding_fit": "Funding range fits",
    "stage_fit": "Stage alignment",
    "business_model_fit": "Business model match",
    "thesis_alignment": "Thematic alignment",
    "risk_alignment": "Risk alignment",
    "semantic_similarity": "Idea similarity"
}

def micro_explanations(breakdown, max_reasons=2, min_score=70):
    """
    Pick top reasons from breakdown for feed cards.
    - max_reasons: how many to show (1–2 is ideal)
    - min_score: ignore weak signals
    """
    if not breakdown:
        return []

    # Sort by score desc
    ranked = sorted(
        breakdown.items(),
        key=lambda x: x[1],
        reverse=True
    )

    reasons = []
    for key, score in ranked:
        if score >= min_score and key in REASON_LABELS:
            reasons.append(REASON_LABELS[key])
        if len(reasons) >= max_reasons:
            break

    # Fallback if nothing crosses threshold
    if not reasons:
        reasons.append("Overall compatibility")

    return reasons
