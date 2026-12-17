"""Pytest fixtures providing an isolated SQLite test database and FastAPI TestClient."""

import os
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Configure test environment before importing app settings
_TEMP_DIR = Path(tempfile.mkdtemp(prefix="c2c_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEMP_DIR / 'test.db').as_posix()}"
os.environ["STORAGE_DIR"] = str(_TEMP_DIR / "storage")
os.environ["EMAIL_TRANSPORT_MODE"] = "mock"
os.environ["DEFAULT_AI_PROVIDER"] = "mock"
os.environ["AUTH_ENABLED"] = "false"
os.environ["MIN_SECONDS_BETWEEN_EMAILS"] = "0"

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.database import Base, get_db  # noqa: E402
from app.email.transport import MockEmailTransport  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.settings_repo import SettingsRepository  # noqa: E402

test_engine = create_engine(
    os.environ["DATABASE_URL"],
    connect_args={"check_same_thread": False},
)


@event.listens_for(test_engine, "connect")
def _set_sqlite_fk(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture()
def db_session():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    MockEmailTransport.sent_messages.clear()
    db = TestingSessionLocal()
    SettingsRepository(db).ensure_default_filter_rules()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
