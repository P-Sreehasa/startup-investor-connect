# backend/app.py
import os
from flask import Flask, request, jsonify, redirect
from flask_cors import CORS
from database.db import get_db_connection
from ml.ranker import rank_investors, rank_startups 
from ml.explain import explain_match
from utils.auth_utils import hash_password, check_password, create_jwt, decode_jwt
from functools import wraps


# SERVE FRONTEND STATIC FILES
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

app = Flask(
    __name__,
    static_folder=frontend_dir,
    static_url_path=""
)
CORS(app)

# Health check
@app.get("/ping")
def ping():
    return "pong", 200

# Serve index.html on root
@app.route("/")
def home():
    return app.send_static_file("index.html")


# AUTH DECORATOR
def jwt_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", None)
        if not auth:
            return jsonify({"error": "Missing Authorization header"}), 401
        parts = auth.split()
        if parts[0].lower() != "bearer" or len(parts) != 2:
            return jsonify({"error": "Invalid Authorization header format. Use: Bearer <token>"}), 401
        token = parts[1]
        try:
            payload = decode_jwt(token)
            request.user = payload  # attach payload (id, role, etc.)
        except Exception as e:
            return jsonify({"error": "Invalid or expired token", "details": str(e)}), 401
        return f(*args, **kwargs)
    return wrapper


# UTIL: fetch single startup/investor by id
def fetch_startup_by_id(cursor, id):
    cursor.execute("SELECT * FROM startups WHERE id=%s", (id,))
    return cursor.fetchone()

def fetch_investor_by_id(cursor, id):
    cursor.execute("SELECT * FROM investors WHERE id=%s", (id,))
    return cursor.fetchone()


# REGISTER STARTUP (with email+password)
@app.post("/startup/register")
def register_startup():
    data = request.json or {}
    required = ["email", "password", "name", "sector", "funding_stage", "funding_needed", "location", "business_model", "startup_type", "product_maturity", "market_served", "customer_segment", "usp", "pitch_text"]
    for k in required:
        if k not in data:
            return jsonify({"error": f"Missing {k}"}), 400

    pwd_hash = hash_password(data["password"])
    # Insert into DB (use columns explicitly to avoid order errors)
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
    INSERT INTO startups (name, email, password_hash, sector, funding_stage, funding_needed, location,
        revenue, growth_rate, team_size, business_model, startup_type, product_maturity,
        market_served, customer_segment, usp, pitch_text)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    vals = (
        data.get("name"), data.get("email"), pwd_hash, data.get("sector"), data.get("funding_stage"),
        data.get("funding_needed"), data.get("location"), data.get("revenue"), data.get("growth_rate"),
        data.get("team_size"), data.get("business_model"), data.get("startup_type"), data.get("product_maturity"),
        data.get("market_served"), data.get("customer_segment"), data.get("usp"), data.get("pitch_text")
    )
    try:
        cursor.execute(query, vals)
        conn.commit()
        new_id = cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "DB error", "details": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

    token = create_jwt({"id": new_id, "role": "startup", "email": data.get("email")})
    return jsonify({"message": "Startup registered", "id": new_id, "token": token})


# REGISTER INVESTOR
@app.post("/investor/register")
def register_investor():
    data = request.json or {}
    required = ["email", "password", "name", "preferred_sectors", "investment_min", "investment_max", "stage_preference", "risk_tolerance", "location", "business_model_preference", "investor_type", "geography_preference", "interest_tags", "investment_thesis"]
    for k in required:
        if k not in data:
            return jsonify({"error": f"Missing {k}"}), 400

    pwd_hash = hash_password(data["password"])
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
    INSERT INTO investors (name, email, password_hash, preferred_sectors, investment_min, investment_max, stage_preference,
        risk_tolerance, location, business_model_preference, investor_type, geography_preference, interest_tags, investment_thesis)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    vals = (
        data.get("name"), data.get("email"), pwd_hash, data.get("preferred_sectors"),
        data.get("investment_min"), data.get("investment_max"), data.get("stage_preference"),
        data.get("risk_tolerance"), data.get("location"), data.get("business_model_preference"),
        data.get("investor_type"), data.get("geography_preference"), data.get("interest_tags"), data.get("investment_thesis")
    )
    try:
        cursor.execute(query, vals)
        conn.commit()
        new_id = cursor.lastrowid
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "DB error", "details": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

    token = create_jwt({"id": new_id, "role": "investor", "email": data.get("email")})
    return jsonify({"message": "Investor registered", "id": new_id, "token": token})



# LOGIN (shared endpoint)
@app.post("/login")
def login():
    data = request.json or {}
    role = data.get("role")
    email = data.get("email")
    password = data.get("password")
    if not role or role not in ("startup", "investor"):
        return jsonify({"error": "role must be 'startup' or 'investor'"}), 400
    if not email or not password:
        return jsonify({"error": "email and password required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if role == "startup":
        cursor.execute("SELECT * FROM startups WHERE email=%s", (email,))
    else:
        cursor.execute("SELECT * FROM investors WHERE email=%s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        return jsonify({"error": "User not found"}), 404

    if not check_password(password, user.get("password_hash") or user.get("password")):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_jwt({"id": user["id"], "role": role, "email": email})
    return jsonify({"message": "Logged in", "token": token, "id": user["id"]})


# RECOMMEND - startup uses investors ranked (Protected by JWT, verifies role=startup)
@app.get("/recommend/startup")
@jwt_required
def recommend_for_startup():
    # token payload has id & role
    payload = request.user
    if payload.get("role") != "startup":
        return jsonify({"error": "Only startups can access this"}), 403

    startup_id = payload.get("id")
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    startup = fetch_startup_by_id(cursor, startup_id)
    if not startup:
        return jsonify([])

    cursor.execute("SELECT * FROM investors")
    investors = cursor.fetchall()
    cursor.close()
    conn.close()

    ranked = rank_investors(startup, investors)
    for r in ranked:
        inv = next(i for i in investors if i["id"] == r["investor_id"])
        r["explanation"] = explain_match(startup, inv, r["score"])

    return jsonify(ranked)


# RECOMMEND - investor uses startups ranked (protected)
@app.get("/recommend/investor")
@jwt_required
def recommend_for_investor():
    payload = request.user
    if payload.get("role") != "investor":
        return jsonify({"error": "Only investors can access this"}), 403

    investor_id = payload.get("id")
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    investor = fetch_investor_by_id(cursor, investor_id)
    if not investor:
        return jsonify([])

    cursor.execute("SELECT * FROM startups")
    startups = cursor.fetchall()
    cursor.close()
    conn.close()

    # rank_startups should be implemented similar to rank_investors
    ranked = rank_startups(investor, startups)
    for r in ranked:
        su = next(s for s in startups if s["id"] == r["startup_id"])
        r["explanation"] = explain_match(su, investor, r["score"])

    return jsonify(ranked)


# Run
if __name__ == "__main__":
    app.run(debug=True)
