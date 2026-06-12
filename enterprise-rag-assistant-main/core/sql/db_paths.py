"""Default SQLite paths for structured queries."""

import os

# Populated by scripts/init_hospital_database.py from Kaggle Excel data
HOSPITAL_DB = "hospital_data.db"
COMPANY_DB = "company_data.db"
CUSTOM_DB = "custom_data.db"

DEFAULT_DB = HOSPITAL_DB


def resolve_db_path(session_active_db: str | None = None) -> str:
    """Pick DB for queries: session override, else hospital, else company fallback."""
    if session_active_db and os.path.isfile(session_active_db):
        return session_active_db
    if os.path.isfile(HOSPITAL_DB):
        return HOSPITAL_DB
    if os.path.isfile(COMPANY_DB):
        return COMPANY_DB
    return HOSPITAL_DB
