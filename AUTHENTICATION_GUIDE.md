# 🔐 Complete Guide to Authentication & User Management in Flask

This guide explains how to build a robust **Authentication System** with **Role-Based Access Control (RBAC)** and an **Admin-Mediated Password Recovery** flow, exactly like the one in the *Startup-Investor Connect* project.

---

## 🛠️ 1. Tech Stack & Prerequisites

To implement this, you need the following Python libraries:

*   **Flask**: The web framework.
*   **Flask-Session** (Optional but recommended): For server-side session management.
*   **bcrypt**: The gold standard for password hashing.
*   **mysql-connector-python**: To talk to your SQL database.

**Installation:**
```bash
pip install flask bcrypt mysql-connector-python
```

---

## 🗄️ 2. Database Schema Design

You need a centralized `users` table for auth, and separate tables for profile details.

**Key Concepts:**
*   **`users` table**: Stores *only* login credentials (Email, Password Hash, Role).
*   **`reset_requested`**: A flag (0/1) to track if a user forgot their password.
*   **`is_temporary_password`**: A flag (0/1) to force users to change their password after an admin reset.

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL, -- Stores the HASH, not real password
    role ENUM('admin', 'startup', 'investor') NOT NULL,
    reset_requested TINYINT(1) DEFAULT 0,     -- 1 = User needs help
    is_temporary_password TINYINT(1) DEFAULT 0 -- 1 = User must change password
);

-- Example Profile Table (linked by ID)
CREATE TABLE startups (
    id INT PRIMARY KEY, -- Same ID as users table
    name VARCHAR(255),
    FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
);
```

---

## 📝 3. Registration Logic (The "Sign Up")

**Concept**: When a user registers, you insert into `users` first to get an ID, then insert into the profile table (`startups` or `investors`).

**Code Snippet (Python/Flask):**
```python
import bcrypt
from flask import request, redirect, session

def register_user():
    # 1. Get Form Data
    email = request.form['email']
    raw_password = request.form['password']
    
    # 2. Hash the Password (CRITICAL SECURITY STEP)
    # We use bcrypt to turn "mypassword" into "$2b$12$..."
    hashed = bcrypt.hashpw(raw_password.encode('utf-8'), bcrypt.gensalt())
    
    # 3. Database Transaction
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Insert into Auth Table
        cursor.execute(
            "INSERT INTO users (email, password, role) VALUES (%s, %s, 'startup')",
            (email, hashed)
        )
        user_id = cursor.lastrowid # Get the new ID
        
        # Insert into Profile Table
        cursor.execute(
            "INSERT INTO startups (id, name) VALUES (%s, %s)",
            (user_id, request.form['company_name'])
        )
        conn.commit()
        
        # 4. Auto-Login (Set Session)
        session['user_id'] = user_id
        session['role'] = 'startup'
        return redirect('/dashboard')
        
    except Exception as e:
        conn.rollback()
        return "Registration Failed: " + str(e)
```

---

## 🔑 4. Login Logic (Authentication)

**Concept**: Verify email exists, then compare the input password with the stored hash.

```python
def login():
    email = request.form['email']
    password = request.form['password']
    
    # 1. Fetch User by Email
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    
    if not user:
        return "User not found"
        
    # 2. Verify Password
    # bcrypt checks if the input matches the stored hash
    if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
        
        # 3. Create Session (Logs them in)
        session['user_id'] = user['id']
        session['role'] = user['role']
        
        # 4. Check for Forced Password Change
        if user['is_temporary_password']:
            return redirect('/force-password-change')
            
        return redirect('/dashboard')
    else:
        return "Invalid Password"
```

---

## 🛡️ 5. Forgot Password Workflow (Admin-Mediated)

This project uses a secure workflow where Admins verify identity before resetting.

### Phase A: User Request
The user enters their email. We *don't* send a link (to avoid email server complexity). We just mark the account.
```python
# User submits 'Forgot Password' form
cursor.execute("UPDATE users SET reset_requested=1 WHERE email=%s", (email,))
# Show message: "Request sent to Admin"
```

### Phase B: Admin Reset
The Admin sees the request in their dashboard. They set a **Temporary Password**.
```python
# Admin submits 'Reset' form
temp_pass = "Temp@123"
hashed_temp = bcrypt.hashpw(temp_pass.encode('utf-8'), bcrypt.gensalt())

# Update User Record: set new password AND flag 'is_temporary_password'
cursor.execute("""
    UPDATE users 
    SET password=%s, reset_requested=0, is_temporary_password=1 
    WHERE id=%s
""", (hashed_temp, user_id))

# Log the temp password to a secure file (simulating email)
log_email(user_email, "Your Temp Password", temp_pass)
```

### Phase C: Force Change
When the user logs in with "Temp@123", the Middleware catches them.

```python
@app.before_request
def check_temp_password():
    # If user is logged in AND has the temporary flag set...
    if 'user_id' in session and session.get('is_temporary_password'):
        # ...block access to everything except the change page
        if request.endpoint != 'force_password_change':
             return redirect('/force-password-change')
```

---

## 🎨 6. Frontend Integration

Your HTML forms should use standard `POST` methods. Avoid complex JavaScript JSON submissions unless you are building a SPA (Single Page App).

**Correct Form (HTML):**
```html
<!-- Login.html -->
<form action="/login" method="POST">
    <input type="email" name="email" required>
    <input type="password" name="password" required>
    <button type="submit">Login</button>
</form>
```

This simple HTML form automatically handles cookies and redirects when paired with the Flask code above. No JavaScript required!
