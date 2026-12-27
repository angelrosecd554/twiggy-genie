
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from pwdlib import PasswordHash
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User


# Load environment variables from the project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


# Read JWT configuration
def get_jwt_settings():
    secret = os.getenv("JWT_SECRET_KEY")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    expiry_minutes = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )

    if not secret:
        raise RuntimeError("JWT_SECRET_KEY is missing from .env")

    if expiry_minutes <= 0:
        raise RuntimeError("Token expiry must be positive")

    return secret, algorithm, expiry_minutes


# Create bearer authentication scheme
bearer_scheme = HTTPBearer(auto_error=False)

# ----------------------------------
# PASSWORD HASHING
# ----------------------------------

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    stored_hash: str
) -> bool:

    return password_hasher.verify(
        plain_password,
        stored_hash
    )

# Generate JWT access token
def create_access_token(user_id: int):

    secret, algorithm, expiry_minutes = get_jwt_settings()

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=expiry_minutes)
    }

    token = jwt.encode(
        payload,
        secret,
        algorithm=algorithm
    )

    return token


# Get the currently authenticated user
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    secret, algorithm, _ = get_jwt_settings()

    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=[algorithm]
        )

        if payload.get("type") != "access":
            raise unauthorized

        user_id = int(payload.get("sub"))

    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise unauthorized

    user = db.get(User, user_id)

    if user is None:
        raise unauthorized

    return user
