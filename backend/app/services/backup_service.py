"""Database backup utility service."""

from datetime import datetime, timezone
from pathlib import Path
import shutil
from urllib.parse import urlparse

from app.config import get_settings


def create_database_backup() -> Path:
    """Create a timestamped backup of the SQLite database in storage/backups."""
    settings = get_settings()
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    if settings.database_url.startswith("sqlite:///"):
        db_path_str = settings.database_url.replace("sqlite:///", "", 1)
        db_path = Path(db_path_str).resolve()
        if not db_path.exists():
            raise FileNotFoundError(f"SQLite database file not found at {db_path}")
        dest = settings.backups_dir / f"c2c_backup_{ts}.db"
        shutil.copy2(db_path, dest)
        return dest

    parsed = urlparse(settings.database_url)
    raise NotImplementedError(
        f"Automated file-copy backup supports SQLite; for {parsed.scheme} use pg_dump."
    )
