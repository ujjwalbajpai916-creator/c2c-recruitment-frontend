"""Password hashing, JWT authentication, and RBAC dependencies."""

from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    subject: str,
    role: str,
    expires_minutes: int = 60 * 24,
) -> str:
    """Create a signed JWT token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


class AuthContext:
    """Authenticated user context for request handling and audit logging."""

    def __init__(self, email: str, role: str, user_id: Optional[int] = None):
        self.email = email
        self.role = role
        self.user_id = user_id


def get_current_auth(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthContext:
    """Return current user context; enforces JWT when AUTH_ENABLED=true."""
    from app.models.user import User
    from app.repositories.settings_repo import SettingsRepository

    settings = get_settings()
    # Allow runtime toggle via AppSetting as well as env
    auth_enabled_setting = SettingsRepository(db).get_bool("auth_enabled", settings.auth_enabled)

    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        email = str(payload.get("sub", ""))
        user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found or inactive",
            )
        return AuthContext(email=user.email, role=user.role, user_id=user.id)

    if auth_enabled_setting:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return AuthContext(email=settings.admin_email, role="admin", user_id=None)


def require_roles(*allowed_roles: str):
    """Dependency factory enforcing RBAC roles."""

    def _checker(auth: AuthContext = Depends(get_current_auth)) -> AuthContext:
        if auth.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{auth.role}' does not have permission for this action",
            )
        return auth

    return _checker
