"""
modules/cost_estimation.py
--------------------------
Repair price list (table: repair_costs) and cost calculations.

* Admin can add services and change prices.
* When a customer chooses an issue, the matching service price is read
  from the database and shown as the estimated cost.
* If the repair is covered by warranty, the customer's estimated
  payable amount becomes 0.
* The admin can set the FINAL cost of a request after inspection.
"""

import sqlite3

from modules.db_connection import execute, fetch_all, fetch_one

COST_DISCLAIMER = ("This is an estimated cost only. The final cost may change "
                   "after the technician inspects the watch.")


def get_all_repair_costs():
    """All services in the price list, cheapest first."""
    return fetch_all(
        """SELECT cost_id, service_name, base_cost, estimated_days, description, updated_at
           FROM repair_costs ORDER BY base_cost"""
    )


def get_service_cost(service_name):
    """Return the price-list row for one service, or None if it does not exist."""
    return fetch_one(
        """SELECT cost_id, service_name, base_cost, estimated_days, description
           FROM repair_costs WHERE service_name = ?""",
        (service_name,),
    )


def calculate_payable_amount(base_cost, warranty_covered):
    """What the customer is expected to pay.

    Covered by warranty -> 0, otherwise -> the base cost of the service.
    """
    if base_cost is None:
        return 0.0
    return 0.0 if warranty_covered else float(base_cost)


def add_repair_cost(service_name, base_cost, estimated_days, description):
    """Admin: add a new service to the price list."""
    if not service_name or not service_name.strip():
        return False, "Service name is required."
    if base_cost < 0 or estimated_days <= 0:
        return False, "Cost cannot be negative and days must be at least 1."
    try:
        execute(
            """INSERT INTO repair_costs (service_name, base_cost, estimated_days, description)
               VALUES (?, ?, ?, ?)""",
            (service_name.strip(), base_cost, int(estimated_days), description.strip() or None),
        )
        return True, f"Service '{service_name}' added."
    except sqlite3.IntegrityError as err:
        if "UNIQUE constraint failed" in str(err):
            return False, "A service with this name already exists."
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def update_repair_cost(cost_id, base_cost, estimated_days, description):
    """Admin: change the price / days / description of an existing service."""
    if base_cost < 0 or estimated_days <= 0:
        return False, "Cost cannot be negative and days must be at least 1."
    result = execute(
        """UPDATE repair_costs
           SET base_cost = ?, estimated_days = ?, description = ?,
               updated_at = DATETIME('now', 'localtime')
           WHERE cost_id = ?""",
        (base_cost, int(estimated_days), description.strip() or None, cost_id),
    )
    if result["rows"] == 0:
        return True, "No changes were made (values are the same)."
    return True, "Price updated successfully."


def set_final_cost(request_id, final_cost):
    """Admin: record the final amount for a service request."""
    if final_cost < 0:
        return False, "Final cost cannot be negative."
    execute("UPDATE service_requests SET final_cost = ?, updated_at = DATETIME('now', 'localtime') WHERE request_id = ?",
            (final_cost, request_id))
    return True, "Final cost saved."
