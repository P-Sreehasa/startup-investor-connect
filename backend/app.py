import os
import pandas as pd
from flask import Flask, request, render_template, redirect, session, flash, url_for
from flask_cors import CORS
from functools import wraps

from utils.validators import *
from utils.auth_utils import hash_password, check_password
from database.db import get_db_connection
from ml.recommender import rank_startup_to_investors, rank_investor_to_startups
from utils.constants import (
    INDIAN_CITIES, FUNDING_STAGES, SECTORS, 
    REVENUE_RANGES, INVESTMENT_RANGES,
    INVESTMENT_VALUES
)
from utils.email_logger import log_email

def group_and_filter_matches(matches):
    """
    Filters matches to ensure strict uniqueness and returns a structured list of up to 2 main cards.
    Each main card can have up to 3 related matches in its modal.
    Total unique matches displayed: up to 8.
    """
    # 1. Strict Deduplication by Name (keeping highest score)
    seen = {}
    for m in matches:
        # Normalize name key
        name = m.get("Name") or m.get("name") or m.get("Investor_Name")
        if not name: 
            continue
            
        if name not in seen or m["score"] > seen[name]["score"]:
            seen[name] = m
            
    # 2. Sort by Score Descending
    unique_matches = sorted(
        seen.values(), 
        key=lambda x: x["score"], 
        reverse=True
    )
    
    # 3. Take Top 8 Unique Matches
    top_picks = unique_matches[:8]
    
    display_matches = []
    
    # Logic: 
    # Match 1 (Main) -> Related: Matches 3, 4, 5
    # Match 2 (Main) -> Related: Matches 6, 7, 8
    
    if len(top_picks) > 0:
        c1 = top_picks[0]
        # Assign indices 2, 3, 4 as related to #1
        c1["related_matches"] = top_picks[2:5]
        
        # Update range_group label for UI consistency if mixing ranges
        # If the main card is high score but related are lower, generic label is safer
        # keeping original logic for now, but ensure it exists
        if "range_group" not in c1:
             c1["range_group"] = "Top"
             
        display_matches.append(c1)
        
    if len(top_picks) > 1:
        c2 = top_picks[1]
        # Assign indices 5, 6, 7 as related to #2
        c2["related_matches"] = top_picks[5:8]
        
        if "range_group" not in c2:
             c2["range_group"] = "Top"
             
        display_matches.append(c2)
        
    # Ensure range_group is set for all related matches too
    for dm in display_matches:
        if "score" in dm:
            s = dm["score"]
            if s >= 90: dm["range_group"] = "90+"
            elif s >= 80: dm["range_group"] = "80-89"
            elif s >= 70: dm["range_group"] = "70-79"
            else: dm["range_group"] = "Below 70"
            
        for rm in dm.get("related_matches", []):
            if "score" in rm:
                s = rm["score"]
                if s >= 90: rm["range_group"] = "90+"
                elif s >= 80: rm["range_group"] = "80-89"
                elif s >= 70: rm["range_group"] = "70-79"
                else: rm["range_group"] = "Below 70"

    return {"matches": display_matches, "below_70_matches": []}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

STARTUPS_DF = pd.read_csv(os.path.join(DATA_DIR, "cleaned", "startup_cleaned.csv"))
INVESTORS_DF = pd.read_csv(os.path.join(DATA_DIR, "cleaned", "investor_cleaned.csv"))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "startup_investor_connect_secret_key")

# --- SESSION SECURITY LOCKDOWN ---
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=False, # Set to True in production with HTTPS
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=1800 # 30 minutes
)
CORS(app)

def login_required(role_or_func=None):
    # Case 1: Used as @login_required (no parentheses)
    if callable(role_or_func):
        f = role_or_func
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                if request.method == "GET":
                     # Optional: Store next URL?
                     pass
                return redirect("/login")
            return f(*args, **kwargs)
        return decorated

    # Case 2: Used as @login_required(role='admin') or @login_required()
    role = role_or_func
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return redirect("/login")
            if role and session.get("role") != role:
                return "Unauthorized", 403
            return f(*args, **kwargs)
        return decorated
    return wrapper

@app.after_request
def add_header(response):
    """
    Add headers to both force latest IE rendering engine or prompt to install Google Chrome Frame,
    and also to cache the rendered page for 0 seconds.
    """
    response.headers['X-UA-Compatible'] = 'IE=Edge,chrome=1'
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['Vary'] = 'Cookie'
    
    # Security Headers
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://code.jquery.com https://cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com https://cdnjs.cloudflare.com; font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; img-src 'self' data:; connect-src 'self';"
    
    return response

@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', error_code="404", error_message="We couldn't find the page you're looking for."), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('error.html', error_code="500", error_message="Our servers are having a bit of a moment. Please try again later."), 500

@app.errorhandler(403)
def access_denied(e):
    return render_template('error.html', error_code="403", error_message="You don't have permission to access this area."), 403


@app.get("/")
def home():
    # Hybrid Stats Strategy: CSV Data + Real DB Counts
    # 1. Startups
    csv_startups = len(STARTUPS_DF)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE role='startup'")
    db_startups = cur.fetchone()[0]
    
    total_startups = csv_startups + db_startups
    
    # 2. Investors
    csv_investors = len(INVESTORS_DF)
    cur.execute("SELECT COUNT(*) FROM users WHERE role='investor'")
    db_investors = cur.fetchone()[0]
    total_investors = csv_investors + db_investors
    
    # 3. Investment Opportunities (Startups seeking funding)
    # For CSV, assume 2% are actively seeking urgent funding (heuristic) or use a static number
    csv_opportunities = 44 
    cur.execute("SELECT COUNT(*) FROM startups WHERE Funding_needed > 0")
    db_opportunities = cur.fetchone()[0]
    total_opportunities = csv_opportunities + db_opportunities
    
    # 4. Matches/Interactions 
    # Heuristic: Total Startups * 0.8 (Hypothetical) + Real Interactions
    csv_matches = int(csv_startups * 0.8)
    # If we had an interactions table populated, we'd query it. For now, just use the heuristic.
    total_matches = csv_matches
    
    conn.close()
    
    # Helper to calculate stats
    # ... (existing stats logic) ...
    return render_template(
        "index.html",
        total_startups=total_startups,
        total_investors=total_investors,
        total_opportunities=total_opportunities,
        total_matches=total_matches
    )

# --- STATIC PAGES ---
@app.route('/about')
def about():
    return render_template('generic.html', 
        title="About Us", 
        subtitle="Empowering Innovation Through Connection",
        content="Startup-Investor Connect is a next-generation platform designed to bridge the gap between visionary entrepreneurs and strategic investors. <br><br> Our mission is to democratize access to capital and investment opportunities, especially for startups in emerging markets (Tier 2 & Tier 3 cities). By leveraging smart matching algorithms, we ensure that every connection has the highest potential for success.")

@app.route('/privacy')
def privacy():
    return render_template('generic.html', 
        title="Privacy Policy", 
        subtitle="Your Data Security is Our Priority",
        content="We value your privacy. This policy outlines how we collect, use, and protect your personal information.<br><br>1. <strong>Data Collection</strong>: We collect only essential information required for matching.<br>2. <strong>Data Usage</strong>: Your data is used exclusively for platform functionality.<br>3. <strong>Security</strong>: We employ industry-standard encryption to safeguard your data.")

@app.route('/terms')
def terms():
    return render_template('generic.html', 
        title="Terms of Service", 
        subtitle="Usage Guidelines",
        content="By using Startup-Investor Connect, you agree to our terms.<br><br>1. <strong>Authenticity</strong>: Users must provide accurate profile information.<br>2. <strong>Respect</strong>: Professional conduct is expected in all interactions.<br>3. <strong>Liability</strong>: The platform is a facilitator and is not liable for investment outcomes.")


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    # If user is logged in, pre-fill name/email? Optional enhancement.
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form['subject']
        message = request.form['message']
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO support_tickets (name, email, subject, message) VALUES (%s, %s, %s, %s)",
                    (name, email, subject, message))
        conn.commit()
        cur.close()
        conn.close()
        
        flash('Your query has been submitted. We will get back to you soon!', 'success')
        return redirect(url_for('contact'))
        
    return render_template('contact.html')


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if session.get('role') != 'admin':
        flash("Unauthorized access.", "error")
        return redirect(url_for('login_page'))

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # 1. Password Reset Requests
    cur.execute("SELECT id, email, role FROM users WHERE reset_requested=1")
    reset_requests = cur.fetchall()

    # 2. Startups
    cur.execute("SELECT * FROM startups")
    startups = cur.fetchall()

    # 3. Investors
    cur.execute("SELECT * FROM investors")
    investors = cur.fetchall()
    
    # 4. Support Tickets (New)
    cur.execute("SELECT * FROM support_tickets ORDER BY status ASC, created_at DESC")
    tickets = cur.fetchall()

    conn.close()

    # --- Analytics Payload ---
    stats = {
        "startups": len(startups),
        "investors": len(investors),
        "tickets_open": sum(1 for t in tickets if t['status'] == 'open'),
        "tickets_resolved": sum(1 for t in tickets if t['status'] == 'resolved')
    }

    return render_template('admin/dashboard.html', 
                           reset_requests=reset_requests,
                           startups=startups,
                           investors=investors,
                           tickets=tickets,
                           stats=stats)

@app.route('/admin/ticket/<int:id>/reply', methods=['POST'])
@login_required
def reply_ticket(id):
    if session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    response = request.form['response']
    
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True) # Dictionary cursor needed to get email
    
    # Get user email
    cur.execute("SELECT email FROM support_tickets WHERE id=%s", (id,))
    ticket_data = cur.fetchone()
    
    cur.execute("UPDATE support_tickets SET admin_response=%s, status='resolved' WHERE id=%s", (response, id))
    conn.commit()
    conn.close()
    
    if ticket_data:
        log_email(ticket_data['email'], f"Reply to Ticket #{id}", response)
    
    flash('Response sent successfully! Ticket resolved.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.before_request
def validate_csrf():
    """
    Primitive manual CSRF protection.
    Generates a token if missing, and validates on POST/PUT/DELETE.
    """
    if 'csrf_token' not in session:
        import secrets
        session['csrf_token'] = secrets.token_hex(16)
    
    if request.method in ["POST", "PUT", "DELETE"]:
        # Skip token check for registration/initial login to avoid deadlocks
        # But for dashboards and admin actions, it's critical
        token = request.form.get("csrf_token")
        if not token or token != session.get("csrf_token"):
            # If it's a login attempt, we can be more lenient on the first try but log it
            if request.path == "/login" and not token:
                return # Allow initial login
            flash("Security check failed: Invalid CSRF token. Please try again.", "error")
            return redirect(request.referrer or "/")

@app.before_request
def check_force_password_change():
    """
    Check if the user has a temporary password. If so, force them
    to change it before they can access any other page besides static or logout.
    Also implements a global 'Wait Time' rate limit for login attempts.
    """
    if "static" in request.path:
        return

    # Basic Rate Limiting Check
    if request.endpoint in ['login', 'request_reset']:
        last_attempt = session.get('last_auth_attempt')
        if last_attempt:
            import time
            elapsed = time.time() - last_attempt
            if elapsed < 2: # 2 second wait between attempts
                flash("Please wait a moment before trying again.", "warning")
                return redirect("/")

    if session.get("is_temporary_password") and request.path not in ["/force-password-change", "/logout"]:
        flash("You must change your temporary password first.", "warning")
        return redirect("/force-password-change")

@app.get("/login")
def login_page():
    # If user is logged in, redirect to dashboard (unless temp pass)
    if "user_id" in session:
         if session.get("is_temporary_password"):
             return redirect("/force-password-change")
             
         role = session.get("role")
         if role == "admin": return redirect("/admin/dashboard")
         if role == "startup": return redirect(f"/startup/dashboard/{session['user_id']}")
         return redirect(f"/investor/dashboard/{session['user_id']}")
         
    return render_template("login/login.html")

@app.post("/login")
def login():
    email = sanitize_email(request.form.get("email", ""))
    password = request.form.get("password", "")

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cur.fetchone()

    if not user:
        import time
        session['last_auth_attempt'] = time.time()
        flash("User not found", "error")
        return redirect("/login")

    if not check_password(password, user["password"]):
        flash("Invalid credentials", "error")
        return redirect("/login")

    session["user_id"] = user["id"]
    session["role"] = user["role"]
    # Provide default for is_temporary_password (0 if None)
    session["is_temporary_password"] = user.get("is_temporary_password", 0)

    if session["is_temporary_password"]:
        return redirect("/force-password-change")

    if user["role"] == "admin":
        return redirect("/admin/dashboard")
    if user["role"] == "startup":
        return redirect(f"/startup/dashboard/{user['id']}")
    return redirect(f"/investor/dashboard/{user['id']}")

@app.post("/request-reset")
def request_reset():
    email = request.form.get("email")
    conn = get_db_connection()
    cur = conn.cursor()
    # Set reset_requested = 1
    cur.execute("UPDATE users SET reset_requested=1 WHERE email=%s", (email,))
    
    if cur.rowcount > 0:
        flash("Request sent to Admin. You will be contacted via email.", "success")
    else:
        # Security: don't reveal if email exists, but for this MVP asking user to register is fine
        flash("Email not found. Please register.", "error")
        
    conn.commit()
    conn.close()
    return redirect("/login")

@app.route("/force-password-change", methods=["GET", "POST"])
def force_password_change():
    if "user_id" not in session:
        return redirect("/login")
        
    if request.method == "POST":
        new_pass = request.form.get("new_password")
        if not validate_password(new_pass):
             flash("""Password must be at least 6 characters, contain one uppercase, one lowercase, and one number""", "error")
             return redirect("/force-password-change")
             
        hashed = hash_password(new_pass)
        user_id = session["user_id"]
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE users SET password=%s, is_temporary_password=0 WHERE id=%s", (hashed, user_id))
        conn.commit()
        conn.close()
        
        session["is_temporary_password"] = 0
        flash("Password updated successfully!", "success")
        
        # Redirect based on role
        if session["role"] == "admin":
             return redirect("/admin/dashboard")
        elif session["role"] == "startup":
             return redirect(f"/startup/dashboard/{user_id}")
        else:
             return redirect(f"/investor/dashboard/{user_id}")

    return render_template("login/force_change.html")

@app.get("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.get("/startup/register")
def startup_register_page():
    if "user_id" in session:
        return redirect(f"/startup/dashboard/{session['user_id']}")
    return render_template("startup/register.html", 
        cities=INDIAN_CITIES, 
        stages=FUNDING_STAGES, 
        sectors=SECTORS,
        rev_ranges=REVENUE_RANGES,
        inv_values=INVESTMENT_VALUES
    )

@app.get("/investor/register")
def investor_register_page():
    if "user_id" in session:
        return redirect(f"/investor/dashboard/{session['user_id']}")
    return render_template("investor/register.html",
        cities=INDIAN_CITIES, 
        stages=FUNDING_STAGES, 
        sectors=SECTORS,
        inv_values=INVESTMENT_VALUES
    )

@app.post("/startup/register")
def register_startup():
    data = request.form

    name = sanitize_text(data.get("Name", ""))
    email = sanitize_email(data.get("Email", ""))
    password = data.get("Password", "")
    funding_needed = data.get("Funding_needed") # Now coming from a select if updated, or text
    team_size = data.get("Team_size")
    revenue = data.get("Revenue") # Now sends max value

    if not validate_name(name):
        flash("Invalid name", "error")
        return redirect("/startup/register")
    if not validate_email(email):
        flash("Invalid email", "error")
        return redirect("/startup/register")
    if not validate_password(password):
        flash("""Password must be at least 6 characters, contain one uppercase, one lowercase, and one number""", "error")
        return redirect("/startup/register")
    
    # Text Length Validation
    pitch = data.get("Pitch_text", "")
    # Customer Segment Removed


    # Strict Pitch Validation
    is_valid_pitch, error_msg = validate_pitch_strict(pitch)
    if not is_valid_pitch:
        flash(error_msg, "error")
        return redirect("/startup/register")

    # Team Size is now a range string (e.g. "1-5"), so we can't use isdigit()
    # Financial Guard
    try:
        funding_clean = int(''.join(filter(str.isdigit, str(funding_needed))))
        if funding_clean < 0 or funding_clean > 1000000000: # Max 1 Billion
            flash("Funding requested must be between 0 and 1,000,000,000.", "error")
            return redirect("/startup/register")
    except:
        flash("Funding needed must be a valid number", "error")
        return redirect("/startup/register")

    # Length Guards
    if len(name) > 100:
        flash("Name is too long (max 100 characters).", "error")
        return redirect("/startup/register")
    if len(pitch) > 5000:
        flash("Pitch is too long (max 5000 characters).", "error")
        return redirect("/startup/register")

    # Revenue Parsing (Range -> Approx Numeric Value for DB)
    # The dropdown now sends the max value directly (e.g. 5000000)
    # But for backward compatibility or if manual input, we check
    try:
        revenue_clean = int(''.join(filter(str.isdigit, str(revenue))))
    except:
        revenue_clean = 0


    hashed = hash_password(password)

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (email, password, role) VALUES (%s,%s,%s)",
            (email, hashed, "startup")
        )
    except Exception as e:
        print(f"Registration Error: {e}")
        flash("Email already registered or invalid data.", "error")
        return redirect("/startup/register")

    user_id = cur.lastrowid

    cur.execute("""
        INSERT INTO startups
        (id, Name, Email, Sector, Funding_stage, Location,
         Funding_needed, Team_size, Revenue,
         Customer_segment, Pitch_text)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        user_id,
        name,
        email,
        data.get("Sector"),
        data.get("Funding_stage"),
        data.get("Location"),
        funding_clean,
        team_size, # Store as string (e.g. "10-50")
        revenue_clean,
        "", # Customer_segment is removed
        data.get("Pitch_text")
    ))

    conn.commit()
    cur.close()
    conn.close()

    session["user_id"] = user_id
    session["role"] = "startup"

    return redirect(f"/startup/dashboard/{user_id}")

@app.post("/investor/register")
def register_investor():
    data = request.form

    name = sanitize_text(data.get("Name", ""))
    email = sanitize_email(data.get("Email", ""))
    password = data.get("Password", "")
    min_inv = data.get("Min_investment")
    max_inv = data.get("Max_investment")

    if not validate_name(name):
        flash("Invalid name", "error")
        return redirect("/investor/register")
    if not validate_email(email):
        flash("Invalid email", "error")
        return redirect("/investor/register")
    if not validate_password(password):
        flash("""Password must be at least 6 characters, contain one uppercase, one lowercase, and one number""", "error")
        return redirect("/investor/register")
        
    try:
        min_val = int(min_inv)
        max_val = int(max_inv)
        if min_val < 0 or max_val < 0:
             flash("Investment values cannot be negative.", "error")
             return redirect("/investor/register")
        if min_val > max_val:
             flash("Minimum investment cannot be greater than maximum.", "error")
             return redirect("/investor/register")
        if max_val > 1000000000: # 1 Billion
             flash("Maximum investment cannot exceed 1,000,000,000.", "error")
             return redirect("/investor/register")
    except:
        flash("Investment values must be numeric.", "error")
        return redirect("/investor/register")

    # Length Guards
    if len(name) > 100:
        flash("Name is too long (max 100 characters).", "error")
        return redirect("/investor/register")

    hashed = hash_password(password)

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (email, password, role) VALUES (%s,%s,%s)",
            (email, hashed, "investor")
        )
    except Exception as e:
        print(f"Registration Error: {e}")
        flash("Email already registered or invalid data.", "error")
        return redirect("/investor/register")

    user_id = cur.lastrowid

    cur.execute("""
        INSERT INTO investors
        (id, Name, Email, Location, Preferred_sectors,
         Stage_preference, Min_investment, Max_investment,
         Risk_tolerance, Preferred_team_size, Past_investments)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        user_id,
        name,
        email,
        data.get("Location"),
        data.get("Preferred_sectors"),
        data.get("Stage_preference"),
        int(min_inv),
        int(max_inv),
        data.get("Risk_tolerance"),
        data.get("Preferred_team_size"),
        data.get("Past_investments")
    ))

    conn.commit()
    cur.close()
    conn.close()

    session["user_id"] = user_id
    session["role"] = "investor"

    return redirect(f"/investor/dashboard/{user_id}")


@app.get("/startup/dashboard/<int:user_id>")
@login_required("startup")
def startup_dashboard(user_id):
    current_user_id = session.get("user_id")
    # SECURITY: Prevent ID guessing. Non-admins can ONLY view their own dashboard.
    if session.get("role") != "admin" and current_user_id != user_id:
        flash("Access denied: You can only view your own dashboard.", "error")
        return redirect(f"/startup/dashboard/{current_user_id}")

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM startups WHERE id=%s", (user_id,))
    startup = cur.fetchone()

    if not startup:
        return "Startup not found", 404

    # DB investors
    cur.execute("SELECT * FROM investors")
    db_investors = cur.fetchall()

    # CSV investors
    csv_investors = INVESTORS_DF.to_dict(orient="records")

    # Remove duplicates (based on Email)
    db_emails = {i["Email"] for i in db_investors}
    filtered_csv = [i for i in csv_investors if i["Email"] not in db_emails]

    investors = db_investors + filtered_csv

    all_matches = rank_startup_to_investors(startup, investors, top_n=20) # Strict by default
    display_matches = group_and_filter_matches(all_matches)
    
    broad_matches = {"matches": []}
    show_broad_prompt = False
    
    if not display_matches["matches"] and not display_matches["below_70_matches"]:
        # Fallback: Fetch broad matches
        all_broad = rank_startup_to_investors(startup, investors, top_n=20, strict=False)
        broad_matches = group_and_filter_matches(all_broad)
        
        # Only prompt if we actually found something broadly
        if broad_matches["matches"] or broad_matches["below_70_matches"]:
            show_broad_prompt = True

    cur.close()
    conn.close()

    return render_template(
        "startup/dashboard.html",
        startup=startup,
        matches=display_matches["matches"],
        broad_matches=broad_matches,
        show_broad_prompt=show_broad_prompt
    )


@app.get("/investor/dashboard/<int:user_id>")
@login_required("investor")
def investor_dashboard(user_id):
    current_user_id = session.get("user_id")
    # SECURITY: Prevent ID guessing. Non-admins can ONLY view their own dashboard.
    if session.get("role") != "admin" and current_user_id != user_id:
        flash("Access denied: You can only view your own dashboard.", "error")
        return redirect(f"/investor/dashboard/{current_user_id}")


    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM investors WHERE id=%s", (user_id,))
    investor = cur.fetchone()

    if not investor:
        return "Investor not found", 404

    # DB startups
    cur.execute("SELECT * FROM startups")
    db_startups = cur.fetchall()

    # CSV startups
    csv_startups = STARTUPS_DF.to_dict(orient="records")

    # Remove duplicates
    db_emails = {s["Email"] for s in db_startups}
    filtered_csv = [s for s in csv_startups if s["Email"] not in db_emails]

    startups = db_startups + filtered_csv

    all_matches = rank_investor_to_startups(investor, startups, top_n=50) 
    display_matches = group_and_filter_matches(all_matches)
    
    broad_matches = {"matches": []}
    show_broad_prompt = False
    
    if not display_matches["matches"] and not display_matches["below_70_matches"]:
        all_broad = rank_investor_to_startups(investor, startups, top_n=50, strict=False)
        broad_matches = group_and_filter_matches(all_broad)
        
        if broad_matches["matches"] or broad_matches["below_70_matches"]:
            show_broad_prompt = True

    cur.close()
    conn.close()

    return render_template(
        "investor/dashboard.html",
        investor=investor,
        matches=display_matches["matches"],
        broad_matches=broad_matches,
        show_broad_prompt=show_broad_prompt
    )




@app.post("/admin/delete-user/<int:user_id>")
@login_required("admin")
def delete_user(user_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    
    # Simulate Notification
    cur.execute("SELECT email FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()
    if user:
        subject = "Application Notification"
        body = "Specific changes have been implemented to your account, or it has been removed by the admin for policy compliance."
        log_email(user['email'], subject, body)
        flash(f"User {user['email']} deleted and notification sent.", "success")
    
    cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    conn.commit()
    conn.close()
    return redirect("/admin/dashboard")

@app.post("/admin/reset-password/<int:user_id>")
@login_required("admin")
def admin_reset_password(user_id):
    temp_password = request.form.get("temp_password")
    
    if not temp_password or len(temp_password) < 4:
        flash("Temporary password too short", "error")
        return redirect("/admin/dashboard")
        
    hashed = hash_password(temp_password)
    
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    
    # Get email
    cur.execute("SELECT email FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()
    
    # Update password, turn off reset_requested, TURN ON is_temporary_password
    cur.execute("""
        UPDATE users 
        SET password=%s, reset_requested=0, is_temporary_password=1 
        WHERE id=%s
    """, (hashed, user_id))
    
    conn.commit()
    conn.close()
    
    if user:
         log_email(user['email'], "Password Reset Successful", f"Your temporary password is: {temp_password}\nPlease login and change it immediately.")
    
    flash(f"Password reset to: {temp_password}. Email sent to user.", "success")
    return redirect("/admin/dashboard")



@app.route("/admin/edit-startup/<int:id>", methods=["GET", "POST"])
@login_required("admin")
def edit_startup(id):
    conn = get_db_connection()
    
    if request.method == "POST":
        d = request.form
        name = sanitize_text(d.get("Name", ""))
        funding_needed = d.get("Funding_needed", "0")
        revenue = d.get("Revenue", "0")

        # Validation Guards
        if len(name) > 100:
            flash("Name is too long (max 100 characters).", "error")
            return redirect(f"/admin/edit-startup/{id}")
            
        try:
            funding_clean = int(''.join(filter(str.isdigit, str(funding_needed))))
            if funding_clean < 0 or funding_clean > 1000000000:
                flash("Funding must be between 0 and 1,000,000,000.", "error")
                return redirect(f"/admin/edit-startup/{id}")
            
            revenue_clean = int(''.join(filter(str.isdigit, str(revenue))))
        except:
            flash("Numeric fields must contain valid numbers.", "error")
            return redirect(f"/admin/edit-startup/{id}")

        cur = conn.cursor()
        cur.execute("""
            UPDATE startups 
            SET Name=%s, Sector=%s, Funding_stage=%s, Location=%s, 
                Funding_needed=%s, Team_size=%s, Revenue=%s
            WHERE id=%s
        """, (
            name, d.get("Sector"), d.get("Funding_stage"), d.get("Location"),
            funding_clean, d.get("Team_size"), revenue_clean, id
        ))
        conn.commit()
        conn.close()
        flash("Startup updated successfully", "success")
        return redirect("/admin/dashboard")
        
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM startups WHERE id=%s", (id,))
    startup = cur.fetchone()
    conn.close()
    return render_template("admin/edit_startup.html", startup=startup)

@app.route("/admin/edit-investor/<int:id>", methods=["GET", "POST"])
@login_required("admin")
def edit_investor(id):
    conn = get_db_connection()
    
    if request.method == "POST":
        d = request.form
        name = sanitize_text(d.get("Name", ""))
        min_inv = d.get("Min_investment", "0")
        max_inv = d.get("Max_investment", "0")

        # Validation Guards
        if len(name) > 100:
            flash("Name is too long (max 100 characters).", "error")
            return redirect(f"/admin/edit-investor/{id}")

        try:
            min_val = int(min_inv)
            max_val = int(max_inv)
            if min_val < 0 or max_val < 0:
                 flash("Investment values cannot be negative.", "error")
                 return redirect(f"/admin/edit-investor/{id}")
            if min_val > max_val:
                 flash("Minimum investment cannot be greater than maximum.", "error")
                 return redirect(f"/admin/edit-investor/{id}")
            if max_val > 1000000000:
                 flash("Maximum investment cannot exceed 1,000,000,000.", "error")
                 return redirect(f"/admin/edit-investor/{id}")
        except:
            flash("Investment values must be numeric.", "error")
            return redirect(f"/admin/edit-investor/{id}")

        cur = conn.cursor()
        cur.execute("""
            UPDATE investors
            SET Name=%s, Location=%s, Preferred_sectors=%s, Stage_preference=%s,
                Min_investment=%s, Max_investment=%s, Risk_tolerance=%s
            WHERE id=%s
        """, (
            name, d.get("Location"), d.get("Preferred_sectors"), d.get("Stage_preference"),
            min_val, max_val, d.get("Risk_tolerance"), id
        ))
        conn.commit()
        conn.close()
        flash("Investor updated successfully", "success")
        return redirect("/admin/dashboard")
        
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM investors WHERE id=%s", (id,))
    investor = cur.fetchone()
    conn.close()
    return render_template("admin/edit_investor.html", investor=investor)

if __name__ == "__main__":
    is_debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=is_debug)
