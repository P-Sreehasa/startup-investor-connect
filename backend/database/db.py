# backend/database/db.py
import mysql.connector
import os

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"), 
        password=os.getenv("DB_PASSWORD", "root"),     
        database=os.getenv("DB_NAME", "startup_investor"),
        auth_plugin="mysql_native_password"
    )

















