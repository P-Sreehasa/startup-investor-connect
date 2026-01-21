# backend/ml/ranker.py
import traceback
from .scoring import score_match   
from .embeddings import embed     

def _safe_embed(text):
    try:
        return embed(text) if text else None
    except Exception:
        return None

def _compute_semantic_score(a_emb, b_emb):
    try:
        if a_emb is None or b_emb is None:
            return 50
        import numpy as np
        from numpy import dot
        from numpy.linalg import norm
        a = np.array(a_emb)
        b = np.array(b_emb)
        sim = float(dot(a, b) / (norm(a) * norm(b) + 1e-9))
        return max(0, min(100, (sim + 1) / 2 * 100))
    except Exception:
        return 50


def _basic_thesis_score(text_a, text_b, keywords=None):
    if not keywords:
        keywords = ["ai", "automation", "saas", "workflow", "productivity", "enterprise", "deeptech"]
    a = (text_a or "").lower()
    b = (text_b or "").lower()
    overlap = sum(1 for w in keywords if w in a and w in b)
    return min(100, overlap * 30)  # 0,30,60,90 cap


# Rank investors for a startup
def rank_investors(startup, investors):
    try:
        results = []

        st_sector = (startup.get("sector") or "").lower()
        st_stage = (startup.get("funding_stage") or "").lower()
        st_bm = (startup.get("business_model") or "").lower()
        st_pitch = (startup.get("pitch_text") or "").lower()
        st_needed = 0
        try:
            st_needed = int(startup.get("funding_needed") or 0)
        except Exception:
            st_needed = 0

        st_embedding = _safe_embed(st_pitch)

        for inv in investors:
            try:
                inv_pref_sectors = (inv.get("preferred_sectors") or "").lower()
                inv_min = inv.get("investment_min") or 0
                inv_max = inv.get("investment_max") or 0
                inv_stage_pref = (inv.get("stage_preference") or "").lower()
                inv_bm_pref = (inv.get("business_model_preference") or "").lower()
                inv_thesis = (inv.get("investment_thesis") or "").lower()
                inv_risk = (inv.get("risk_tolerance") or "").lower()

                # sector
                sector_score = 100 if st_sector and st_sector in inv_pref_sectors else 0

                # funding fit
                if inv_min and inv_max and st_needed:
                    if inv_min <= st_needed <= inv_max:
                        funding_score = 100
                    else:
                        # distance-based degrade
                        mid = (inv_min + inv_max) / 2
                        diff = abs(st_needed - mid)
                        denom = max(1, (inv_max - inv_min))
                        funding_score = max(0, min(100, 50 - (diff/denom) * 50))
                else:
                    funding_score = 50

                # stage
                stage_score = 100 if st_stage and st_stage in inv_stage_pref else 0

                # business model
                bm_score = 100 if st_bm and st_bm in inv_bm_pref else 0

                # thesis overlap
                thesis_score = _basic_thesis_score(st_pitch, inv_thesis)

                # risk alignment
                risk_score = 50
                if inv_risk and st_stage:
                    if inv_risk == "high" and st_stage in ["idea", "mvp", "prototype"]:
                        risk_score = 100
                    elif inv_risk == "medium" and st_stage in ["mvp", "seed"]:
                        risk_score = 75
                    elif inv_risk == "low" and st_stage in ["series a", "series b"]:
                        risk_score = 90
                    else:
                        risk_score = 40

                # semantic similarity
                inv_emb = _safe_embed(inv_thesis)
                semantic_score = _compute_semantic_score(st_embedding, inv_emb)

                # combine (weights can be tuned)
                w = {"sector":0.20,"funding":0.18,"stage":0.15,"bm":0.12,"thesis":0.12,"risk":0.08,"semantic":0.15}
                final_score = (
                    sector_score*w["sector"] + funding_score*w["funding"] + stage_score*w["stage"] +
                    bm_score*w["bm"] + thesis_score*w["thesis"] + risk_score*w["risk"] + semantic_score*w["semantic"]
                )
                final_score = round(final_score,2)

                breakdown = {
                    "sector_fit": int(round(sector_score)),
                    "funding_fit": int(round(funding_score)),
                    "stage_fit": int(round(stage_score)),
                    "business_model_fit": int(round(bm_score)),
                    "thesis_alignment": int(round(thesis_score)),
                    "risk_alignment": int(round(risk_score)),
                    "semantic_similarity": int(round(semantic_score))
                }

                # explanation (reuse explain module if present)
                try:
                    from .explain import explain_match
                    explanation = explain_match(startup, inv, final_score)
                except Exception:
                    explanation = f"Score breakdown: {breakdown}"

                results.append({
                    "investor_id": inv.get("id"),
                    "name": inv.get("name") or inv.get("company") or "Investor",
                    "score": final_score,
                    "breakdown": breakdown,
                    "explanation": explanation
                })
            except Exception:
                print("Error scoring investor id:", inv.get("id"))
                traceback.print_exc()

        results = sorted(results, key=lambda x: x["score"], reverse=True)
        return results

    except Exception:
        print("rank_investors failed:")
        traceback.print_exc()
        return []


# Rank startups for an investor
def rank_startups(investor, startups):
    try:
        results = []

        inv_sectors = (investor.get("preferred_sectors") or "").lower()
        inv_min = investor.get("investment_min") or 0
        inv_max = investor.get("investment_max") or 0
        inv_stage_pref = (investor.get("stage_preference") or "").lower()
        inv_bm = (investor.get("business_model_preference") or "").lower()
        inv_thesis = (investor.get("investment_thesis") or "").lower()
        inv_risk = (investor.get("risk_tolerance") or "").lower()

        inv_embedding = _safe_embed(inv_thesis)

        for s in startups:
            try:
                sector_score = 100 if s.get("sector") and s["sector"].lower() in inv_sectors else 0

                try:
                    needed = int(s.get("funding_needed") or 0)
                except Exception:
                    needed = 0

                if inv_min and inv_max and needed:
                    funding_score = 100 if (inv_min <= needed <= inv_max) else max(0, 50 - abs(needed - ((inv_min+inv_max)/2)) / (max(1, (inv_max-inv_min))) * 50)
                    funding_score = max(0, min(100, funding_score))
                else:
                    funding_score = 50

                st_stage = (s.get("funding_stage") or "").lower()
                stage_score = 100 if st_stage and st_stage in inv_stage_pref else 0

                bm_score = 100 if s.get("business_model") and s["business_model"].lower() in inv_bm else 0

                st_pitch = (s.get("pitch_text") or "").lower()
                thesis_score = _basic_thesis_score(st_pitch, inv_thesis)

                risk_score = 50
                if inv_risk and st_stage:
                    if inv_risk == "high" and st_stage in ["idea", "mvp", "prototype"]:
                        risk_score = 100
                    elif inv_risk == "medium" and st_stage in ["mvp", "seed"]:
                        risk_score = 75
                    elif inv_risk == "low" and st_stage in ["series a", "series b"]:
                        risk_score = 90
                    else:
                        risk_score = 40

                semantic_score = _compute_semantic_score(inv_embedding, _safe_embed(st_pitch))

                w = {"sector":0.20,"funding":0.18,"stage":0.15,"bm":0.12,"thesis":0.12,"risk":0.08,"semantic":0.15}
                final_score = (
                    sector_score*w["sector"] + funding_score*w["funding"] + stage_score*w["stage"] +
                    bm_score*w["bm"] + thesis_score*w["thesis"] + risk_score*w["risk"] + semantic_score*w["semantic"]
                )
                final_score = round(final_score,2)

                breakdown = {
                    "sector_fit": int(round(sector_score)),
                    "funding_fit": int(round(funding_score)),
                    "stage_fit": int(round(stage_score)),
                    "business_model_fit": int(round(bm_score)),
                    "thesis_alignment": int(round(thesis_score)),
                    "risk_alignment": int(round(risk_score)),
                    "semantic_similarity": int(round(semantic_score))
                }

                try:
                    from .explain import explain_match
                    explanation = explain_match(s, investor, final_score)
                except Exception:
                    explanation = f"Score breakdown: {breakdown}"

                results.append({
                    "startup_id": s.get("id"),
                    "name": s.get("name") or s.get("startup_name") or "Startup",
                    "score": final_score,
                    "breakdown": breakdown,
                    "explanation": explanation
                })

            except Exception:
                print("Error scoring startup id:", s.get("id"))
                traceback.print_exc()

        results = sorted(results, key=lambda x: x["score"], reverse=True)
        return results

    except Exception:
        print("rank_startups failed:")
        traceback.print_exc()
        return []
