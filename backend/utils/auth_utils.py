import os
import jwt
import bcrypt
from datetime import datetime, timedelta

JWT_SECRET = os.environ.get("JWT_SECRET", "project-startup_investor")
JWT_ALGORITHM = "HS256"
JWT_EXP_DELTA_MINUTES = 60*24

def hash_password(plain_text_password: str) -> str:
    return bcrypt.hashpw(
        plain_text_password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode()

def check_password(plain_text_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_text_password.encode("utf-8"),
        hashed_password.encode()
    )

def create_jwt(payload: dict) -> str:
    data = payload.copy()
    data.update({
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXP_DELTA_MINUTES),
        "iat": datetime.utcnow()
    })
    token = jwt.encode(data, JWT_SECRET, algorithm=JWT_ALGORITHM)

    if isinstance(token, bytes):
        token = token.decode()

    return token

def decode_jwt(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
