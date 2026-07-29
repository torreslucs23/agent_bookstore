from datetime import datetime, timedelta, timezone
from uuid import uuid4
from typing import Any, Dict, List, Optional

from jose import JWTError, jwt

from app.core.settings import settings

def create_access_token(
    user_id: int, email: str, full_name: str, roles: List[str], expires_delta: Optional[timedelta] = None
) -> str:
    """Generate a JWT access token."""
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode = {
        "sub": str(user_id),
        "email": email,
        "full_name": full_name,
        "roles": roles,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_password_reset_token(subject: str, expires_minutes: int = 15) -> str:
    """Generate a short-lived JWT used for password reset links."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)

    to_encode = {
        "sub": str(subject),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "token_type": "password_reset",
    }

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(subject: str) -> str:
    """Generate a JWT refresh token."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode = {
        "sub": str(subject),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": uuid4().hex,
        "token_type": "refresh",
    }
    
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def verify_password_reset_token(token: str) -> str | None:
    try:
        decoded_token = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return decoded_token.get("sub")
    except JWTError:
        return None


def create_invite_token(email: str, role: str, employee_type: Optional[str] = None) -> str:
    """Generate a JWT used for user invite links. Valid for 3 days."""
    expire = datetime.now(timezone.utc) + timedelta(days=3)

    to_encode = {
        "sub": email,
        "role": role,
        "employee_type": employee_type,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "token_type": "invite",
    }

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_invite_token(token: str) -> Dict[str, Any] | None:
    """Decode and validate an invite token. Returns payload or None if invalid."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("token_type") != "invite":
            return None
        return payload
    except JWTError:
        return None
