"""
modules/spare_parts.py
----------------------
Smart spare parts management (tables: spare_parts, repair_parts).

Stock status is calculated, not stored:
    quantity == 0                      -> "Out of Stock"
    quantity <= minimum_stock_level    -> "Low Stock"
    otherwise                          -> "In Stock"

When a technician records that a part was used in a repair, ONE
transaction does three things:
    1. starts an immediate write-locked transaction
    2. checks there is enough stock  (stock can never become negative)
    3. reduces the stock and saves the usage in repair_parts
"""

import sqlite3

from modules.db_connection import execute, fetch_all, transaction

ALL_MODELS = "All Models"


# ---------------------------------------------------------------------
# Pure helper functions (no database)
# ---------------------------------------------------------------------
def get_stock_status(quantity, minimum_level):
    """Return 'Out of Stock', 'Low Stock' or 'In Stock'."""
    if quantity <= 0:
        return "Out of Stock"
    if quantity <= minimum_level:
        return "Low Stock"
    return "In Stock"


def is_part_compatible(compatible_model, watch_brand, watch_model):
    """A part fits a watch if it is for 'All Models' or if its compatible
    model name appears inside '<brand> <model>' (case-insensitive).

    Example: part "Titan Edge" fits watch brand "Titan", model "Edge Ceramic".
    """
    if compatible_model.strip().lower() == ALL_MODELS.lower():
        return True
    full_name = f"{watch_brand} {watch_model}".lower()
    return compatible_model.strip().lower() in full_name


def _add_status(parts):
    for part in parts:
        part["stock_status"] = get_stock_status(part["quantity_available"],
                                                part["minimum_stock_level"])
    return parts


# ---------------------------------------------------------------------
# Reading parts
# ---------------------------------------------------------------------
def get_all_parts():
    """Every spare part with its calculated stock status."""
    return _add_status(fetch_all("SELECT * FROM spare_parts ORDER BY part_code"))


def get_low_stock_parts():
    """Parts at or below their minimum stock level (includes out of stock)."""
    return _add_status(fetch_all(
        """SELECT * FROM spare_parts
           WHERE quantity_available <= minimum_stock_level
           ORDER BY quantity_available"""
    ))


def get_compatible_parts(watch_brand, watch_model):
    """Parts that fit a particular watch."""
    return [p for p in get_all_parts()
            if is_part_compatible(p["compatible_model"], watch_brand, watch_model)]


def get_parts_for_request(request_id):
    """Parts already recorded for one repair."""
    return fetch_all(
        """SELECT rp.repair_part_id, rp.part_id, sp.part_code, sp.part_name,
                  rp.quantity_used, rp.unit_price_at_use,
                  rp.quantity_used * rp.unit_price_at_use AS line_total, rp.added_at
           FROM repair_parts rp
           JOIN spare_parts sp ON sp.part_id = rp.part_id
           WHERE rp.request_id = ?
           ORDER BY rp.added_at""",
        (request_id,),
    )


# ---------------------------------------------------------------------
# Admin: add / edit / delete / restock
# ---------------------------------------------------------------------
def _validate_part(part_code, part_name, compatible_model, quantity, minimum_level, price):
    if not part_code.strip() or not part_name.strip() or not compatible_model.strip():
        return False, "Part code, part name and compatible model are required."
    if quantity < 0 or minimum_level < 0 or price < 0:
        return False, "Quantity, minimum level and price cannot be negative."
    return True, ""


def add_part(part_code, part_name, compatible_model, quantity, minimum_level, price):
    ok, msg = _validate_part(part_code, part_name, compatible_model, quantity, minimum_level, price)
    if not ok:
        return False, msg
    try:
        execute(
            """INSERT INTO spare_parts (part_code, part_name, compatible_model,
                   quantity_available, minimum_stock_level, unit_price)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (part_code.strip().upper(), part_name.strip(), compatible_model.strip(),
             int(quantity), int(minimum_level), price),
        )
        return True, f"Part {part_code.upper()} added."
    except sqlite3.IntegrityError as err:
        if "UNIQUE constraint failed" in str(err):
            return False, "A part with this code already exists."
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def update_part(part_id, part_name, compatible_model, quantity, minimum_level, price):
    ok, msg = _validate_part("x", part_name, compatible_model, quantity, minimum_level, price)
    if not ok:
        return False, msg
    execute(
        """UPDATE spare_parts
           SET part_name = ?, compatible_model = ?, quantity_available = ?,
               minimum_stock_level = ?, unit_price = ?
           WHERE part_id = ?""",
        (part_name.strip(), compatible_model.strip(), int(quantity),
         int(minimum_level), price, part_id),
    )
    return True, "Part updated."


def delete_part(part_id):
    """Delete a part. Not allowed if it has been used in any repair (foreign key)."""
    try:
        result = execute("DELETE FROM spare_parts WHERE part_id = ?", (part_id,))
        if result["rows"] == 0:
            return False, "Part not found."
        return True, "Part deleted."
    except sqlite3.IntegrityError as err:
        if "FOREIGN KEY constraint failed" in str(err):
            return False, ("This part has been used in repairs, so it cannot be deleted. "
                           "Set its quantity to 0 instead.")
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def adjust_stock(part_id, change):
    """Add (positive change) or remove (negative change) stock safely."""
    with transaction() as cursor:
        cursor.execute("SELECT quantity_available FROM spare_parts "
                       "WHERE part_id = ?", (part_id,))
        part = cursor.fetchone()
        if part is None:
            return False, "Part not found."
        new_quantity = part["quantity_available"] + int(change)
        if new_quantity < 0:
            return False, (f"Not enough stock. Only {part['quantity_available']} "
                           f"available, cannot remove {abs(change)}.")
        cursor.execute("UPDATE spare_parts SET quantity_available = ? WHERE part_id = ?",
                       (new_quantity, part_id))
    return True, f"Stock updated. New quantity: {new_quantity}."


# ---------------------------------------------------------------------
# Technician: record parts used in a repair
# ---------------------------------------------------------------------
def record_part_usage(request_id, part_id, quantity, user_id, technician_id):
    """Use 'quantity' units of a part for a repair and reduce stock.

    All checks and changes happen inside one transaction.
    """
    quantity = int(quantity)
    if quantity <= 0:
        return False, "Quantity must be at least 1."

    with transaction() as cursor:
        # 1. The request must be assigned to this technician and still open
        cursor.execute("""SELECT status FROM service_requests
                          WHERE request_id = ? AND technician_id = ?""",
                       (request_id, technician_id))
        request = cursor.fetchone()
        if request is None:
            return False, "You can only add parts to requests assigned to you."
        if request["status"] in ("Completed", "Delivered"):
            return False, "Cannot add parts to a finished repair."

        # 2. Check stock inside the immediate transaction
        cursor.execute("""SELECT part_name, quantity_available, unit_price
                          FROM spare_parts WHERE part_id = ?""", (part_id,))
        part = cursor.fetchone()
        if part is None:
            return False, "Part not found."
        if part["quantity_available"] < quantity:
            return False, (f"Not enough stock for {part['part_name']}: only "
                           f"{part['quantity_available']} available. Consider setting the "
                           f"status to 'Waiting for Parts'.")

        # 3. Reduce stock
        cursor.execute("""UPDATE spare_parts
                          SET quantity_available = quantity_available - ?
                          WHERE part_id = ?""", (quantity, part_id))

        # 4. Save usage (add to the existing line if this part was already used)
        cursor.execute("SELECT repair_part_id FROM repair_parts "
                       "WHERE request_id = ? AND part_id = ?", (request_id, part_id))
        existing = cursor.fetchone()
        if existing:
            cursor.execute("""UPDATE repair_parts SET quantity_used = quantity_used + ?
                              WHERE repair_part_id = ?""",
                           (quantity, existing["repair_part_id"]))
        else:
            cursor.execute("""INSERT INTO repair_parts
                                  (request_id, part_id, quantity_used, unit_price_at_use, added_by)
                              VALUES (?, ?, ?, ?, ?)""",
                           (request_id, part_id, quantity, part["unit_price"], user_id))
    return True, f"Recorded {quantity} x {part['part_name']}. Stock reduced."


def remove_part_usage(repair_part_id, technician_id):
    """Undo a recorded part (for mistakes) and put the quantity back in stock."""
    with transaction() as cursor:
        cursor.execute(
            """SELECT rp.part_id, rp.quantity_used, sr.status
               FROM repair_parts rp
               JOIN service_requests sr ON sr.request_id = rp.request_id
               WHERE rp.repair_part_id = ? AND sr.technician_id = ?""",
            (repair_part_id, technician_id),
        )
        row = cursor.fetchone()
        if row is None:
            return False, "Record not found or not your request."
        if row["status"] in ("Completed", "Delivered"):
            return False, "Cannot change parts of a finished repair."
        cursor.execute("""UPDATE spare_parts
                          SET quantity_available = quantity_available + ?
                          WHERE part_id = ?""", (row["quantity_used"], row["part_id"]))
        cursor.execute("DELETE FROM repair_parts WHERE repair_part_id = ?", (repair_part_id,))
    return True, "Part removed and stock returned."
