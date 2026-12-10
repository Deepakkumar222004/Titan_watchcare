"""
modules/warranty.py
-------------------
Digital warranty management (table: warranties).

Warranty status is calculated with simple date logic, it is not stored:

    no warranty row                 -> "Not Registered"
    today <= warranty_expiry_date   -> "Active"
    today >  warranty_expiry_date   -> "Expired"

The admin enters and updates warranty records. Customers can only view
the warranties of their own watches. There is no connection to any
external Titan company system.
"""

import sqlite3
from datetime import date

from modules.db_connection import execute, fetch_all, fetch_one, transaction


def get_warranty_status(expiry_date, today=None):
    """Return 'Active', 'Expired' or 'Not Registered' using today's date."""
    if expiry_date is None:
        return "Not Registered"
    today = today or date.today()
    return "Active" if today <= expiry_date else "Expired"


def get_days_remaining(expiry_date, today=None):
    """Days left until expiry (0 if already expired, None if no warranty)."""
    if expiry_date is None:
        return None
    today = today or date.today()
    return max((expiry_date - today).days, 0)


def validate_warranty_dates(purchase_date, start_date, expiry_date):
    """Basic rules for warranty dates. Returns (True, '') or (False, error)."""
    if start_date < purchase_date:
        return False, "Warranty start date cannot be before the purchase date."
    if expiry_date <= start_date:
        return False, "Warranty expiry date must be after the start date."
    return True, ""


def get_warranty_for_watch(watch_id):
    """Warranty row for one watch (or None)."""
    return fetch_one("SELECT * FROM warranties WHERE watch_id = ?", (watch_id,))


def get_customer_warranties(customer_id):
    """Every watch of ONE customer with its warranty details (if any).

    LEFT JOIN keeps watches that have no warranty record yet.
    """
    rows = fetch_all(
        """SELECT w.watch_id, w.brand, w.model, w.serial_number, w.purchase_date,
                  wr.warranty_id, wr.warranty_start_date, wr.warranty_expiry_date,
                  wr.purchase_store, wr.invoice_number, wr.purchase_price, wr.notes
           FROM watches w
           LEFT JOIN warranties wr ON wr.watch_id = w.watch_id
           WHERE w.customer_id = ?
           ORDER BY w.watch_id""",
        (customer_id,),
    )
    for row in rows:
        row["warranty_status"] = get_warranty_status(row["warranty_expiry_date"])
        row["days_remaining"] = get_days_remaining(row["warranty_expiry_date"])
    return rows


def get_all_warranty_records():
    """Admin: every watch in the system with owner and warranty details."""
    rows = fetch_all(
        """SELECT w.watch_id, w.brand, w.model, w.serial_number, w.purchase_date,
                  u.full_name AS customer_name,
                  wr.warranty_id, wr.warranty_start_date, wr.warranty_expiry_date,
                  wr.purchase_store, wr.invoice_number, wr.purchase_price, wr.notes
           FROM watches w
           JOIN users u ON u.user_id = w.customer_id
           LEFT JOIN warranties wr ON wr.watch_id = w.watch_id
           ORDER BY w.watch_id"""
    )
    for row in rows:
        row["warranty_status"] = get_warranty_status(row["warranty_expiry_date"])
        row["days_remaining"] = get_days_remaining(row["warranty_expiry_date"])
    return rows


def save_warranty(watch_id, start_date, expiry_date, purchase_store,
                  invoice_number, purchase_price, notes):
    """Admin: create a warranty record, or update it if the watch already has one."""
    watch = fetch_one("SELECT purchase_date FROM watches WHERE watch_id = ?", (watch_id,))
    if watch is None:
        return False, "Watch not found."
    ok, msg = validate_warranty_dates(watch["purchase_date"], start_date, expiry_date)
    if not ok:
        return False, msg
    if not purchase_store.strip() or not invoice_number.strip():
        return False, "Purchase store and invoice number are required."
    if purchase_price < 0:
        return False, "Purchase price cannot be negative."

    try:
        with transaction() as cursor:
            cursor.execute("SELECT warranty_id FROM warranties WHERE watch_id = ?",
                           (watch_id,))
            existing = cursor.fetchone()
            values = (start_date, expiry_date, purchase_store.strip(),
                      invoice_number.strip(), purchase_price, notes.strip() or None)
            if existing:
                cursor.execute(
                    """UPDATE warranties
                       SET warranty_start_date = ?, warranty_expiry_date = ?,
                           purchase_store = ?, invoice_number = ?,
                           purchase_price = ?, notes = ?,
                           updated_at = DATETIME('now', 'localtime')
                       WHERE watch_id = ?""",
                    values + (watch_id,),
                )
                return True, "Warranty record updated."
            cursor.execute(
                """INSERT INTO warranties
                       (warranty_start_date, warranty_expiry_date, purchase_store,
                        invoice_number, purchase_price, notes, watch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                values + (watch_id,),
            )
        return True, "Warranty record created."
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def delete_warranty(warranty_id):
    """Admin: remove a warranty record."""
    result = execute("DELETE FROM warranties WHERE warranty_id = ?", (warranty_id,))
    if result["rows"] == 0:
        return False, "Warranty record not found."
    return True, "Warranty record deleted."
