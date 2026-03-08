import mysql.connector
import os

def init_db():
    print("Initializing Database...")
    
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
    DB_NAME = os.getenv("DB_NAME", "startup_investor")

    # Connect
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            auth_plugin="mysql_native_password" 
        )
        cur = conn.cursor()
    except mysql.connector.Error as err:
        print(f"Error connecting: {err}")
        try:
             # Try connecting without DB to create it
            conn = mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                auth_plugin="mysql_native_password"
            )
            cur = conn.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            conn.database = DB_NAME
            print(f"Database '{DB_NAME}' created/selected.")
        except Exception as e:
            print(f"Critical error: {e}")
            return

    # Read Constraints
    # We need to enforce foreign key checks 0 to allow drops
    cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
    
    # Read Schema
    schema_path = os.path.join(os.path.dirname(__file__), "database", "schema.sql")
    with open(schema_path, "r") as f:
        schema_sql = f.read()

    # Execute statements
    statements = schema_sql.split(";")
    for stmt in statements:
        if stmt.strip():
            try:
                cur.execute(stmt)
                print(f"Executed: {stmt[:30]}...")
            except Exception as e:
                print(f"Error executing statement: {e}\nStatement: {stmt}")
    
    # Create an Admin User if not exists
    print("Seeding Admin User...")
    import bcrypt
    
    admin_email = os.environ.get("ADMIN_EMAIL")
    admin_pass = os.environ.get("ADMIN_PASSWORD")

    if not admin_email or not admin_pass:
        import getpass
        # Import validators from utils package (assuming init_db is run from backend/)
        import sys
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from utils.validators import validate_email, validate_password

        print("\n=== Admin Credential Setup ===")
        print("Please enter the credentials you want to use for the Admin account.")
        
        while True:
            admin_email = input("Enter Admin Email: ").strip()
            if not admin_email:
                print("Email cannot be empty.")
                continue
            if not validate_email(admin_email):
                print("Invalid email format (e.g., user@example.com).")
                continue
            break
        
        while True:
            admin_pass = getpass.getpass("Enter Admin Password (hidden): ").strip()
            if not admin_pass:
                print("Password cannot be empty.")
                continue
            if not validate_password(admin_pass):
                print("Weak Password! Must be at least 6 chars, with uppercase, lowercase, and number.")
                continue
            break
        print("==============================\n")
    
    hashed = bcrypt.hashpw(admin_pass.encode("utf-8"), bcrypt.gensalt()).decode()
    
    try:
        cur.execute("SELECT id FROM users WHERE email=%s", (admin_email,))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO users (email, password, role) VALUES (%s, %s, %s)",
                (admin_email, hashed, "admin")
            )
            print(f"Admin user created: {admin_email} / {admin_pass}")
            conn.commit()
        else:
             print("Admin user already exists.")
             
    except Exception as e:
        print(f"Error creating admin: {e}")

    cur.close()
    conn.close()
    print("Database Initialized Successfully.")
    
if __name__ == "__main__":
    init_db()
