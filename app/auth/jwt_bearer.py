from typing import Callable, List, Optional

from fastapi import Depends, HTTPException, status, WebSocket, WebSocketException
from fastapi.security import OAuth2PasswordBearer
from jose import ExpiredSignatureError, JWTError
from pydantic import BaseModel, ValidationError
from sqlmodel import Session
from app.models.user import User

from app.core.settings import settings
from app.auth.jwt_handler import decode_token
from app.core.database import get_session

class TokenPayload(BaseModel):
    """Schema for validating the JWT payload structure."""
    sub: str
    exp: int
    roles: List[str] = []

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"/auth/login"
)

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """Validate the access token and return the user identifier."""
    try:
        payload = decode_token(token)
        token_data = TokenPayload(**payload)
        return token_data.sub
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (JWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_user_with_roles(required_roles: Optional[List[str]] = None) -> Callable[[str], str]:
    """Create a dependency that validates the token and checks for required roles."""
    def _inner(token: str = Depends(oauth2_scheme)) -> str:
        try:
            payload = decode_token(token)
            token_data = TokenPayload(**payload)
            
            if required_roles:
                user_roles = set(token_data.roles)
                if "admin" not in user_roles and not any(r in user_roles for r in required_roles):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Insufficient permissions",
                        headers={"WWW-Authenticate": "Bearer"},
                    )
                    
            return token_data.sub
        except ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except (JWTError, ValidationError):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
    return _inner

async def get_current_user_ws(
    websocket: WebSocket,
    token: str | None = None,
    session: Session = Depends(get_session)
) -> User:
    """Validate token from query parameters and return the User instance for WebSockets."""
    if not token:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Token is missing")
        
    try:
        payload = decode_token(token)
        token_data = TokenPayload(**payload)
    except ExpiredSignatureError:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Token has expired")
    except (JWTError, ValidationError):
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token")

    user = session.get(User, int(token_data.sub))
    
    if not user or not user.is_active:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="User inactive or not found")
        
    return user