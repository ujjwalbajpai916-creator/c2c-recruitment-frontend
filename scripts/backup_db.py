"""CLI script to create a timestamped backup of the SQLite database."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.backup_service import create_database_backup  # noqa: E402


if __name__ == "__main__":
    backup_path = create_database_backup()
    print(f"Database backup created at: {backup_path}")
