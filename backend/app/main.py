"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models.user import User
from app.repositories.settings_repo import SettingsRepository
from app.routes import (
    analytics,
    auth,
    candidates,
    followups,
    jobs,
    outreach,
    recruiters,
    replies,
    resumes,
    settings as settings_routes,
)
from app.utils.logger import get_logger
from app.utils.security import hash_password

logger = get_logger(__name__)


def _bootstrap_defaults() -> None:
    cfg = get_settings()
    init_db()
    db = SessionLocal()
    try:
        SettingsRepository(db).ensure_default_filter_rules()
        admin = db.query(User).filter(User.email == cfg.admin_email.lower()).first()
        if not admin:
            db.add(
                User(
                    email=cfg.admin_email.lower(),
                    full_name="System Administrator",
                    hashed_password=hash_password(cfg.admin_password),
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _bootstrap_defaults()
    logger.info("C2C Recruitment & Outreach Automation backend started.")
    yield


app_settings = get_settings()
app = FastAPI(
    title=app_settings.app_name,
    version="1.0.0",
    description="AI-Powered USA Corp-to-Corp (C2C) Recruitment & Outreach Automation Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "service": app_settings.app_name}


app.include_router(auth.router)
app.include_router(candidates.router)
app.include_router(recruiters.router)
app.include_router(jobs.router)
app.include_router(resumes.router)
app.include_router(outreach.router)
app.include_router(followups.router)
app.include_router(replies.router)
app.include_router(analytics.router)
app.include_router(settings_routes.router)
