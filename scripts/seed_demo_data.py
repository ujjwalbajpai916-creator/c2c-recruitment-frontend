"""CLI script to load clearly-labelled demo data into the local database."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.services.demo_service import seed_demo_dataset  # noqa: E402


if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        res = seed_demo_dataset(db, actor="cli_seed")
        print(res)
    finally:
        db.close()
