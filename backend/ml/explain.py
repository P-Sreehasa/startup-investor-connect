def explain_match(startup, investor, score):
    reasons = []
    analysis = []

    # Extract fields safely
    st_name = startup.get("name", "Startup")
    inv_name = investor.get("name", "Investor")

    # -----------------------------
    # 1. Sector / Industry Alignment
    # -----------------------------
    st_sector = (startup.get("sector") or "").lower()
    inv_sectors = (investor.get("preferred_sectors") or "").lower()

    if st_sector and inv_sectors:
        if st_sector in inv_sectors:
            reasons.append("✔ **Sector Match**")
            analysis.append(
                f"- The startup operates in **{startup['sector']}**, which is explicitly listed in the investor’s preferred sectors."
            )
        else:
            analysis.append(
                f"- Sector mismatch: Startup is in **{startup['sector']}**, but investor prefers sectors: {investor['preferred_sectors']}."
            )

    # -----------------------------
    # 2. Funding Range Fit
    # -----------------------------
    needed = startup.get("funding_needed")
    inv_min = investor.get("investment_min")
    inv_max = investor.get("investment_max")

    if needed and inv_min and inv_max:
        if inv_min <= needed <= inv_max:
            reasons.append("✔ **Funding Requirement Fits Investor Range**")
            analysis.append(
                f"- Startup needs **₹{needed:,}**, which is within the investor’s investment range of **₹{inv_min:,} – ₹{inv_max:,}**."
            )
        else:
            analysis.append(
                f"- Funding range mismatch: Startup needs **₹{needed:,}**, but investor typically invests **₹{inv_min:,} – ₹{inv_max:,}**."
            )

    # -----------------------------
    # 3. Stage Compatibility
    # -----------------------------
    st_stage = (startup.get("funding_stage") or "").lower()
    inv_stage_pref = (investor.get("stage_preference") or "").lower()

    if st_stage and inv_stage_pref:
        if st_stage in inv_stage_pref:
            reasons.append("✔ **Startup Stage Matches Investor Preference**")
            analysis.append(
                f"- The startup is at **{startup['funding_stage']}** stage, which matches the investor’s preferred stages: {investor['stage_preference']}."
            )
        else:
            analysis.append(
                f"- Stage mismatch: Startup is **{startup['funding_stage']}**, but investor prefers **{investor['stage_preference']}**."
            )

    # -----------------------------
    # 4. Business Model Match
    # -----------------------------
    st_bm = (startup.get("business_model") or "").lower()
    inv_bm = (investor.get("business_model_preference") or "").lower()

    if st_bm and inv_bm:
        if st_bm in inv_bm:
            reasons.append("✔ **Business Model Alignment**")
            analysis.append(
                f"- Both startup and investor align on **{startup['business_model']}** business model."
            )
        else:
            analysis.append(
                f"- Business model mismatch: Startup model is **{startup['business_model']}**, "
                f"while investor prefers: {investor['business_model_preference']}."
            )

    # -----------------------------
    # 5. Thesis / Pitch Keyword Overlap
    # -----------------------------
    st_pitch = (startup.get("pitch_text") or "").lower()
    inv_thesis = (investor.get("investment_thesis") or "").lower()

    if st_pitch and inv_thesis:
        keywords = ["ai", "automation", "saas", "workflow", "productivity", "enterprise", "efficiency", "deeptech"]
        overlap = [k for k in keywords if k in st_pitch and k in inv_thesis]

        if overlap:
            reasons.append("✔ **Thematic Alignment Between Pitch & Thesis**")
            analysis.append(
                f"- Overlapping themes detected: **{', '.join(overlap)}**.\n"
                f"- This indicates shared interest areas between startup’s pitch and investor’s thesis."
            )
        else:
            analysis.append("- No major keyword overlap between pitch and thesis.")

    # -----------------------------
    # 6. Risk–Stage Compatibility
    # -----------------------------
    risk = (investor.get("risk_tolerance") or "").lower()

    if risk and st_stage:
        if risk == "high" and st_stage in ["idea", "mvp", "prototype"]:
            reasons.append("✔ **Risk Profile Suits Early Stage Startup**")
            analysis.append(
                "- Investor has **high risk tolerance**, suitable for early-stage ventures (Idea/MVP)."
            )
        elif risk == "medium" and st_stage in ["mvp", "seed"]:
            reasons.append("✔ **Investor Risk Profile Aligns With Startup Stage**")
            analysis.append(
                "- **Medium risk tolerance** fits well with the startup’s current traction stage."
            )
        elif risk == "low" and st_stage in ["series a", "series b"]:
            reasons.append("✔ **Risk Averse Investor Suits Growth Stage Startup**")
        else:
            analysis.append(
                f"- Risk-Stage mismatch: Investor is **{investor['risk_tolerance']} risk**, "
                f"but startup is in **{startup['funding_stage']}** stage."
            )

    # -----------------------------
    # FINAL STRUCTURED EXPLANATION
    # -----------------------------
    if not reasons:
        reasons.append("⚠ **General Compatibility (AI Similarity Model)**")
        analysis.append(
            "- No strong rule-based matches found.\n"
            "- The match is generated primarily from semantic similarity between pitch and thesis."
        )

    explanation = f"""
=================================
MATCH ANALYSIS REPORT
=================================

🔵 **Startup:** {st_name}
🟢 **Investor:** {inv_name}

⭐ **Overall Compatibility Score:** {score:.2f}/100  
(Generated using a hybrid model: semantic similarity + rule-based alignment)

---------------------------------
🎯 KEY MATCH REASONS
---------------------------------
{chr(10).join(reasons)}

---------------------------------
📌 DETAILED ANALYSIS
---------------------------------
{chr(10).join(analysis)}

---------------------------------
📘 Summary
---------------------------------
This match is determined by analyzing:
• Sector & industry fit  
• Funding needs vs investor range  
• Stage suitability  
• Business model alignment  
• Thematic overlap (pitch vs thesis)  
• Risk–Stage compatibility  
• Semantic similarity of business descriptions  

This explanation helps founders and investors understand **why** this match is meaningful and how it aligns with their preferences.
    """

    return explanation.strip()
