import os
import datetime

LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs", "emails.log")

def log_email(to_email, subject, body):
    """
    Simulates sending an email by logging it to a file.
    """
    # Ensure logs directory exists
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Security: Redact temporary passwords from logs
    safe_body = body
    if "temporary password is:" in body:
        import re
        safe_body = re.sub(r"(temporary password is: )\S+", r"\1[REDACTED]", body)

    entry = f"""
[EMAIL SENT - {timestamp}]
To: {to_email}
Subject: {subject}
Body:
{safe_body}
-------------------------------------------------------
"""
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry)
        return True
    except Exception:
        return False
