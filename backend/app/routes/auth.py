"""Authentication and user management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.repositories.audit_repo import AuditRepository
from app.repositories.settings_repo import SettingsRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.utils.security import (
    AuthContext,
    create_access_token,
    get_current_auth,
    hash_password,
    require_roles,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(subject=user.email, role=user.role)
    AuditRepository(db).log(action="user_login", entity_type="user", entity_id=user.id, actor=user.email)
    return TokenResponse(access_token=token, email=user.email, role=user.role, full_name=user.full_name)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_roles("admin")),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if payload.role not in {"admin", "operator", "viewer"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    AuditRepository(db).log(action="user_registered", entity_type="user", entity_id=user.id, actor=auth.email)
    return user


@router.get("/me")
def get_me(db: Session = Depends(get_db), auth: AuthContext = Depends(get_current_auth)):
    settings = get_settings()
    auth_enabled = SettingsRepository(db).get_bool("auth_enabled", settings.auth_enabled)
    return {
        "email": auth.email,
        "role": auth.role,
        "auth_enabled": auth_enabled,
    }
