
import sqlite3
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Storage directories
STORAGE_DIR = BASE_DIR / "storage"
ORIGINALS_DIR = STORAGE_DIR / "originals"

# Database location
DATABASE_PATH = STORAGE_DIR / "guardianai.db"

# Create required directories
STORAGE_DIR.mkdir(exist_ok=True)
ORIGINALS_DIR.mkdir(exist_ok=True)


def get_database_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_database_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                phash TEXT,
                dhash TEXT,
                width INTEGER,
                height INTEGER,
                file_size INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Upgrade existing database
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(assets)"
            )
        }

        if "dhash" not in columns:
            connection.execute(
                "ALTER TABLE assets ADD COLUMN dhash TEXT"
            )

        if "width" not in columns:
            connection.execute(
                "ALTER TABLE assets ADD COLUMN width INTEGER"
            )

        if "height" not in columns:
            connection.execute(
                "ALTER TABLE assets ADD COLUMN height INTEGER"
            )

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_assets_sha256
            ON assets(sha256)
        """)

        connection.commit()

    finally:
        connection.close()
