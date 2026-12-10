"""
modules/db_connection.py
------------------------
Everything related to connecting to SQLite lives in this one file.

Other modules never call sqlite3 directly. Instead they use the
small helper functions below:

    fetch_all(query, params)   -> list of rows (each row is a dict)
    fetch_one(query, params)   -> one row (dict) or None
    execute(query, params)     -> runs INSERT / UPDATE / DELETE, returns info
    transaction()              -> "with" block for several related changes

All queries use ? placeholders (parameterized queries). The values are
sent separately to SQLite, so user input can never change the SQL command.
This protects the application from SQL injection.

The database is stored locally in a single file: watchcare.db
No external database server or .env configuration is required.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(PROJECT_ROOT, "watchcare.db")


# ---------------------------------------------------------------------
# Date / Datetime adapters & converters for SQLite
# (ensures DATE columns return datetime.date and DATETIME return datetime.datetime)
# ---------------------------------------------------------------------
def _adapt_date(val):
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d %H:%M:%S")
    return val.isoformat()


def _adapt_datetime(val):
    return val.strftime("%Y-%m-%d %H:%M:%S")


def _convert_date(raw):
    text = raw.decode("utf-8").strip()
    return date.fromisoformat(text[:10])


def _convert_datetime(raw):
    text = raw.decode("utf-8").strip()
    return datetime.fromisoformat(text)


sqlite3.register_adapter(date, _adapt_date)
sqlite3.register_adapter(datetime, _adapt_datetime)
sqlite3.register_converter("DATE", _convert_date)
sqlite3.register_converter("DATETIME", _convert_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_datetime)


class _DictCursor:
    """Thin wrapper around sqlite3.Cursor returning plain dicts for rows."""

    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=()):
        self._cursor.execute(query, params or ())
        return self

    def executemany(self, query, seq_of_params):
        self._cursor.executemany(query, seq_of_params)
        return self

    def fetchone(self):
        row = self._cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self._cursor.fetchall()]

    def close(self):
        self._cursor.close()

    def __getattr__(self, name):
        return getattr(self._cursor, name)


def get_db_path():
    """Return the path to the SQLite database file."""
    return os.environ.get("WATCHCARE_DB_PATH") or DEFAULT_DB_PATH


def get_connection():
    """Open and return a new SQLite connection.

    Sets row_factory = sqlite3.Row for dictionary-style column access and
    enables foreign key enforcement on every connection.
    """
    conn = sqlite3.connect(
        get_db_path(),
        detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
        timeout=30.0,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def fetch_all(query, params=None):
    """Run a SELECT query and return all rows as a list of dictionaries.

    Example:
        rows = fetch_all("SELECT * FROM watches WHERE customer_id = ?", (5,))
        rows[0]["model"]  ->  "Edge Ceramic"
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        rows = [dict(row) for row in cursor.fetchall()]
        cursor.close()
        return rows
    finally:
        conn.close()


def fetch_one(query, params=None):
    """Run a SELECT query and return only the first row (or None)."""
    rows = fetch_all(query, params)
    return rows[0] if rows else None


def execute(query, params=None):
    """Run one INSERT, UPDATE or DELETE statement and save (commit) it.

    Returns a dictionary:
        {"last_id": id of the inserted row, "rows": number of rows changed}
    If anything goes wrong the change is rolled back and the error is raised.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()
        result = {"last_id": cursor.lastrowid, "rows": cursor.rowcount}
        cursor.close()
        return result
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def transaction():
    """Run several related SQL statements as ONE unit of work.

    Usage:
        with transaction() as cursor:
            cursor.execute("UPDATE ...", (...))
            cursor.execute("INSERT ...", (...))

    Acquires a write lock immediately (BEGIN IMMEDIATE) so concurrent checks
    and updates stay atomic. If every statement succeeds, all changes are
    committed together. If any statement fails, ALL changes are rolled back.
    """
    conn = get_connection()
    cursor = _DictCursor(conn.cursor())
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def test_connection():
    """Return (True, message) if SQLite is reachable, otherwise (False, error)."""
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
        conn.close()
        return True, f"Connected to SQLite database ({os.path.basename(get_db_path())}) successfully."
    except sqlite3.Error as err:
        return False, str(err)
