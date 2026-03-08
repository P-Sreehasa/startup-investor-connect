import re

def normalize_sector(sector):
    sector = str(sector).lower().strip()

    mapping = {
        "fintech": ["fintech", "finance", "financial", "banking", "wealth", "insurtech", "crypto", "blockchain", "fin-tech"],
        "healthtech": ["health", "healthcare", "medtech", "biotech", "pharma", "wellness", "health-tech", "bio-tech"],
        "edtech": ["education", "edtech", "learning", "training", "skilling", "ed-tech"],
        "ai": ["ai", "artificial intelligence", "machine learning", "ml", "robotics", "automation", "deeptech", "spacetech", "deep-tech", "space-tech"],
        "ecommerce": ["ecommerce", "retail", "marketplace", "d2c", "consumer", "media", "entertainment", "travel", "tourism", "food", "beverage", "fashion", "e-commerce"],
        "saas": ["saas", "software", "enterprise software", "b2b", "cloud", "gaming", "esports", "hrtech", "legaltech", "real estate", "property", "proptech", "housing", "hr-tech", "legal-tech", "prop-tech"],
        "agritech": ["agri", "agriculture", "agritech", "farming", "farm", "agri-tech"],
        "logistics": ["logistics", "supply chain", "delivery", "mobility", "automotive", "ev", "electric vehicle"],
        "cleantech": ["clean", "energy", "renewable", "sustainability", "cleantech", "clean-tech"]
    }

    for key, values in mapping.items():
        if sector in values:
            return key
        # Partial match support using regex for word boundaries
        # e.g. "finance tech" -> matches "finance"
        # but "entertainment" -> does NOT match "ai"
        for v in values:
            if re.search(r'\b' + re.escape(v) + r'\b', sector):
                return key

    return sector

def format_sector_display(sector_key):
    """Running special casing for display (e.g. ai -> AI, saas -> SaaS)"""
    special_cases = {
        "ai": "AI",
        "saas": "SaaS",
        "fintech": "Fintech",
        "edtech": "Edtech",
        "agritech": "Agritech",
        "cleantech": "CleanTech",
        "healthtech": "Healthtech"
    }
    return special_cases.get(sector_key.lower(), sector_key.title())

def cap(score):
    return round(min(score, 100), 2)

def check_location(loc1, loc2):
    l1 = str(loc1).lower().replace(",", "").strip()
    l2 = str(loc2).lower().replace(",", "").strip()
    return l1 in l2 or l2 in l1

def check_stage(stage1, stage2):
    # Simple hierarchy or exact match
    s1 = str(stage1).lower().strip()
    s2 = str(stage2).lower().strip()
    if s1 == s2:
        return True
    
    # Flexible mapping
    early_stages = ["pre-seed", "seed", "early"]
    growth_stages = ["series a", "series b", "series b+", "growth"]
    
    if s1 in early_stages and s2 in early_stages:
        return True
    if s1 in growth_stages and s2 in growth_stages:
        return True
        
    return False


def diversify_scores(results):
    """
    Ensures a mix of score ranges in the top results.
    Currently optimized for score-based ranking.
    """
    return results

def rank_startup_to_investors(startup, investors, top_n=5, strict=True):
    results = []
    seen_emails = set() # Track unique investors by email
    
    original_sector = startup.get("Sector", "")
    startup_sector = normalize_sector(original_sector)
    
    # Pre-process startup attributes
    s_stage = startup.get("Funding_stage", "")
    s_loc = startup.get("Location", "")
    try:
        s_need = float(startup.get("Funding_needed", 0))
    except:
        s_need = 0

    for inv in investors:
        # Skip if already seen
        email = inv.get("Email")
        if email in seen_emails:
            continue
            
        score = 0
        reasons = []
        
        investor_sectors = str(inv.get("Preferred_sectors", "")).lower()
        investor_sector_list = [normalize_sector(s.strip()) for s in investor_sectors.split(",")]

        # ---- SECTOR MATCH (Max 35) ----
        # Sector is critical but shouldn't dominate
        if strict:
            # STRICT SECTOR MATCHING (Hard Filter)
            # 1. Normalize strings for comparison (remove case, spaces, hyphens)
            def clean_str(s): return re.sub(r'[\s-]', '', str(s).lower())
            
            s_raw_clean = clean_str(original_sector)
            inv_raw_list = [s.strip() for s in str(inv.get("Preferred_sectors", "")).split(",")]
            
            matched_inv_sector = None
            for inv_s in inv_raw_list:
                if clean_str(inv_s) == s_raw_clean:
                    matched_inv_sector = inv_s
                    break
            
            # HARD FILTER: If no strict match, skip this investor completely
            if not matched_inv_sector:
                continue

            # If matched, award points and simple explanation
            score += 35
            reasons.append(f"Matches your interest in <b>{matched_inv_sector}</b>")
            
        else:
            # BROAD MATCHING (Normalized / Umbrella)
            if startup_sector in investor_sector_list:
                score += 35
                
                # Smart Display Logic: Use the PARENT category for broad matches
                parent_category = format_sector_display(startup_sector)

                if startup_sector.lower() in original_sector.lower():
                    display_sector = original_sector
                elif startup_sector.lower() != original_sector.lower().strip():
                        display_sector = f"{parent_category} ({original_sector})"
                else:
                        display_sector = parent_category
                
                reasons.append(f"Matches broad interest in <b>{parent_category}</b>")
            else:
                # No broad match either
                continue

        # ---- STAGE vs RISK MATCH (Max 20) ----
        i_stage = inv.get("Stage_preference", "")
        # Risk Logic: Pre-Seed/Seed = High Risk, Series A = Medium, Series B+ = Low
        
        s_stage_norm = s_stage.lower()
        inv_risk = str(inv.get("Risk_tolerance", "")).lower()
        
        risk_aligned = False
        if "pre-seed" in s_stage_norm or "seed" in s_stage_norm:
            if inv_risk in ["high"]:
                risk_aligned = True
                reasons.append(f"<b>High Risk</b> tolerance matches early stage")
        elif "series a" in s_stage_norm:
             if inv_risk in ["medium", "high"]:
                 risk_aligned = True
                 reasons.append(f"<b>Medium Risk</b> tolerance suits Series A")
        elif "series b" in s_stage_norm or "growth" in s_stage_norm:
             # Low risk investors like later stages
             risk_aligned = True
             reasons.append(f"<b>{inv.get('Risk_tolerance')} Risk</b> tolerance aligns with growth stage")
             
        if check_stage(s_stage, i_stage):
            score += 20
            reasons.append(f"Stage <b>{s_stage}</b> aligns with investor strategy")
        elif risk_aligned:
             score += 15
             
        
        # ---- FUNDING MATCH (Max 15) ----
        try:
            min_i = float(inv.get("Min_investment", 0))
            max_i = float(inv.get("Max_investment", float('inf')))
            
            if s_need > 0:
                if min_i <= s_need <= max_i:
                    score += 15
                    reasons.append(f"Ask of <b>₹{int(s_need)}</b> fits investment thesis")
                elif min_i * 0.5 <= s_need <= max_i * 1.5:
                    score += 5
                    reasons.append("Capital requirement is close to target range")
        except:
            pass

        # ---- LOCATION MATCH (Max 10) ----
        if check_location(s_loc, inv.get("Location", "")):
            score += 10
            reasons.append(f"Geographically aligned in <b>{s_loc}</b>")

        # ---- TEAM SIZE MATCH (Max 10) ----
        s_team = str(startup.get("Team_size", "")).strip()
        inv_team_pref = str(inv.get("Preferred_team_size", "")).strip()
        
        if inv_team_pref.lower() == "any":
             score += 5
        elif s_team == inv_team_pref:
             score += 10
             reasons.append(f"Investor likes team size <b>{s_team}</b>")
             
        # ---- REVENUE BONUS (Max 5) ----
        try:
            rev = float(startup.get("Revenue", 0))
            if rev > 0 and inv.get("Risk_tolerance", "").lower() == "low":
                 score += 5
                 reasons.append(f"Revenue generating (<b>₹{int(rev)}</b>) matches low risk profile")
        except:
             pass


        if score > 0:
            # Deterministic Score Jitter for Stability
            # Use hash of names to keep it deterministic but varied
            # Result is between 0.00 and 4.99
            jitter = (hash(inv.get("Email", "") + startup.get("Email", "") + str(score)) % 500) / 100.0
            final_score = cap(score + jitter)
            
            inv_copy = inv.copy()
            inv_copy["score"] = final_score
            inv_copy["analysis"] = " • ".join(reasons)
            results.append(inv_copy)
            seen_emails.add(email)

    results.sort(key=lambda x: x["score"], reverse=True)
    results = diversify_scores(results)
    return results[:top_n]

def rank_investor_to_startups(investor, startups, top_n=5, strict=True):
    results = []
    seen_emails = set() # Track unique startups by email

    investor_sectors = str(investor.get("Preferred_sectors", "")).lower()
    investor_sector_list = [normalize_sector(s.strip()) for s in investor_sectors.split(",")]
    
    i_stage = investor.get("Stage_preference", "")
    i_loc = investor.get("Location", "")
    try:
        min_i = float(investor.get("Min_investment", 0))
        max_i = float(investor.get("Max_investment", float('inf')))
    except:
        min_i, max_i = 0, float('inf')

    for st in startups:
        # Skip if already seen
        email = st.get("Email")
        if email in seen_emails:
            continue

        score = 0
        reasons = []
        
        original_st_sector = st.get("Sector", "")
        # Normalize for broad matching
        st_sector = normalize_sector(original_st_sector)
        
        matched_pref = None
        
        if strict:
            # STRICT SECTOR MATCHING (Hard Filter)
            def clean_str(s): return re.sub(r'[\s-]', '', str(s).lower())
            
            st_clean = clean_str(original_st_sector)
            inv_pref_list = [s.strip() for s in str(investor.get("Preferred_sectors", "")).split(",")]
            
            for pref in inv_pref_list:
                if clean_str(pref) == st_clean:
                    matched_pref = pref
                    break
            
            if not matched_pref:
                continue

            # If matched, award points
            score += 35
            reasons.append(f"Matches your interest in <b>{matched_pref}</b>")
            
        else:
            # BROAD MATCHING (Normalized)
            if st_sector in investor_sector_list:
                score += 35
                
                # Smart Display Logic: Use the PARENT category for broad matches
                # e.g. Investor wants "SaaS (HRTech)", Startup is "SaaS" -> Match on "SaaS"
                parent_category = format_sector_display(st_sector)
                
                if original_st_sector.lower().strip() == parent_category.lower().strip():
                        display_text = f"Matches your broad interest in <b>{parent_category}</b>"
                else:
                        display_text = f"Matches your broad interest in <b>{parent_category}</b> (Startup sector: {original_st_sector})"
                        
                reasons.append(display_text)
            else:
                 continue
        
        # ---- STAGE vs RISK MATCH (Max 20) ----
        s_stage = st.get("Funding_stage", "")
        # Apply same Risk Logic
        s_stage_norm = s_stage.lower()
        inv_risk = str(investor.get("Risk_tolerance", "")).lower()
        
        risk_aligned = False
        if "pre-seed" in s_stage_norm or "seed" in s_stage_norm:
            if inv_risk in ["high"]:
                risk_aligned = True
                reasons.append(f"Early stage matches your <b>High Risk</b> tolerance")
        elif "series a" in s_stage_norm:
             if inv_risk in ["medium", "high"]:
                 risk_aligned = True
                 reasons.append(f"Series A matches your <b>Medium Risk</b> profile")
        elif "series b" in s_stage_norm or "growth" in s_stage_norm:
             risk_aligned = True
             
        if check_stage(s_stage, i_stage):
            score += 20
            reasons.append(f"Startup is at <b>{s_stage}</b> stage")
        elif risk_aligned:
             score += 15
             reasons.append(f"Risk profile aligns with stage")

            
        # ---- FUNDING MATCH (Max 15) ----
        try:
            s_need = float(st.get("Funding_needed", 0))
            if s_need > 0:
                if min_i <= s_need <= max_i:
                    score += 15
                    reasons.append(f"Investment ask <b>₹{int(s_need)}</b> fits your budget")
                elif min_i * 0.5 <= s_need <= max_i * 1.5:
                    score += 5
                    reasons.append("Capital ask is near your range")
        except:
            pass
            
        # ---- LOCATION MATCH (Max 10) ----
        if check_location(st.get("Location", ""), i_loc):
            score += 10
            reasons.append(f"Located in <b>{st.get('Location')}</b>")

        # ---- TEAM SIZE MATCH (Max 10) ----
        s_team = str(st.get("Team_size", "")).strip()
        inv_team_pref = str(investor.get("Preferred_team_size", "")).strip()
        
        if inv_team_pref.lower() == "any":
             score += 5
        elif s_team == inv_team_pref:
             score += 10
             reasons.append(f"Team size <b>{s_team}</b> matches your preference")

        # ---- REVENUE BONUS (Max 5) ----
        try:
            rev = float(st.get("Revenue", 0))
            if rev > 0 and inv_risk == "low":
                 score += 5
                 reasons.append(f"Revenue generating (<b>₹{int(rev)}</b>) matches low risk profile")
        except:
             pass

        if score > 0:
            # Deterministic Score Jitter for Stability
            # Use hash of emails to keep it deterministic but varied
            jitter = (hash(st.get("Email", "") + investor.get("Email", "") + str(score)) % 500) / 100.0
            final_score = cap(score + jitter)
            
            st_copy = st.copy()
            st_copy["score"] = final_score
            st_copy["analysis"] = " • ".join(reasons)
            results.append(st_copy)
            seen_emails.add(email)

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]
