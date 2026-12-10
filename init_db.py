"""
init_db.py  -  Database initialisation for TITAN WATCHCARE (SQLite)
-------------------------------------------------------------------
The Streamlit app calls ensure_database_initialized() automatically on
startup, so manual setup is NOT required to run `streamlit run app.py`.

You can also run this script directly whenever you want to create or
reset the local SQLite database (watchcare.db):

    python init_db.py            create watchcare.db + tables, add demo data if empty
    python init_db.py --reset    DELETE watchcare.db and build it again from scratch
    python init_db.py --no-seed  create tables only, without demo data
"""

import os
import sqlite3
import sys

from modules.db_connection import get_connection, get_db_path

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(PROJECT_ROOT, "database", "schema.sql")
SEED_FILE = os.path.join(PROJECT_ROOT, "database", "seed_data.sql")

REQUIRED_TABLES = {
    "users",
    "technicians",
    "watches",
    "warranties",
    "repair_costs",
    "service_requests",
    "repair_updates",
    "spare_parts",
    "repair_parts",
}


def _read_sql_file(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def is_database_ready():
    """Return True if watchcare.db exists, has all 9 tables, and has user records."""
    db_path = get_db_path()
    if not os.path.exists(db_path):
        return False
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
        existing = {row["name"] for row in rows}
        if not REQUIRED_TABLES.issubset(existing):
            return False
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        return user_count > 0
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def initialise_database(reset=False, seed=True):
    """Create the SQLite database file, all 9 tables, and optional demo data."""
    db_path = get_db_path()
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    if reset and os.path.exists(db_path):
        print(f"Removing existing database '{db_path}' ...")
        os.remove(db_path)

    conn = get_connection()
    try:
        conn.executescript(_read_sql_file(SCHEMA_FILE))
        print(
            "All 9 tables are ready: users, technicians, watches, warranties, "
            "repair_costs, service_requests, repair_updates, spare_parts, repair_parts"
        )

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if seed and user_count == 0:
            conn.executescript(_read_sql_file(SEED_FILE))
            conn.commit()
            print("Demo data inserted (9 users, 8 watches, 8 service requests, 12 spare parts).")
        elif seed:
            print(f"Demo data skipped: the users table already has {user_count} row(s).")
    except sqlite3.Error as err:
        conn.rollback()
        print(f"ERROR: {err}")
        raise
    finally:
        conn.close()


def ensure_database_initialized():
    """Initialise and seed watchcare.db automatically if missing or incomplete."""
    if not is_database_ready():
        initialise_database(reset=False, seed=True)


if __name__ == "__main__":
    try:
        initialise_database(reset="--reset" in sys.argv, seed="--no-seed" not in sys.argv)
        print("\nDone! Start the app with:  streamlit run app.py")
    except sqlite3.Error as err:
        print(f"\nCould not initialise the SQLite database: {err}")
        sys.exit(1)
