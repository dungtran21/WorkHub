import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text

from app.infrastructure.db.session import engine

with engine.connect() as conn:
    print("Kết nối OK:", conn.execute(text("select current_database()")).scalar())
