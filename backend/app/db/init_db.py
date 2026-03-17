"""
Run this script once to create all database tables.
Usage:
    python backend/app/db/init_db.py
"""
import sys
import os

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from backend.app.db.database import Base, engine
from backend.app.db import models  # noqa: F401 — import so models are registered

def init():
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully.")
    print(f"   DB path: {engine.url}")

if __name__ == "__main__":
    init()
