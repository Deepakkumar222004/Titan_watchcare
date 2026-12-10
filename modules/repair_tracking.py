"""
modules/repair_tracking.py
--------------------------
Service requests and smart repair tracking.

Workflow (statuses must follow these arrows):

    Request Submitted -> Assigned -> Under Repair <-> Waiting for Parts
                                          |
                                          v
                                      Completed -> Delivered

Every change of status is saved in TWO places inside ONE transaction:
    1. service_requests.status         (the current status)
    2. a new row in repair_updates     (the history: old, new, who, when)

The repair_updates rows are used to draw the timeline the customer sees.
"""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from modules.db_connection import fetch_all, fetch_one, transaction
from modules.diagnosis import get_preliminary_diagnosis
from modules.utils import STATUS_FLOW, format_datetime, status_badge

# Which statuses are allowed to follow each status
ALLOWED_TRANSITIONS = {
    "Request Submitted": ["Assigned"],
    "Assigned": ["Under Repair", "Waiting for Parts"],
    "Under Repair": ["Waiting for Parts", "Completed"],
    "Waiting for Parts": ["Under Repair"],
    "Completed": ["Delivered"],
    "Delivered": [],
}

# One SELECT used by every "get request" function below.
# It joins 5 tables so a single row has everything a page needs.
REQUEST_SELECT = """
    SELECT sr.request_id, sr.watch_id, sr.technician_id, sr.issue_type,
           sr.issue_description, sr.image_path, sr.possible_problem,
           sr.recommended_service, sr.estimated_cost, sr.final_cost,
           sr.warranty_covered, sr.status, sr.diagnosis_notes, sr.completion_notes,
           sr.expected_completion_date, sr.created_at, sr.updated_at, sr.completed_at,
           w.brand, w.model, w.serial_number, w.customer_id,
           cu.full_name AS customer_name, cu.phone AS customer_phone,
           cu.email AS customer_email,
           tu.full_name AS technician_name
    FROM service_requests sr
    JOIN watches w        ON w.watch_id = sr.watch_id
    JOIN users cu         ON cu.user_id = w.customer_id
    LEFT JOIN technicians t ON t.technician_id = sr.technician_id
    LEFT JOIN users tu    ON tu.user_id = t.user_id
"""


# ---------------------------------------------------------------------
# Pure workflow rules (no database) - easy to test
# ---------------------------------------------------------------------
def get_next_statuses(current_status):
    """List of statuses that may come after current_status."""
    return ALLOWED_TRANSITIONS.get(current_status, [])


def is_valid_transition(old_status, new_status):
    """True if moving from old_status to new_status is allowed."""
    return new_status in get_next_statuses(old_status)


# ---------------------------------------------------------------------
# Reading requests
# ---------------------------------------------------------------------
def get_customer_requests(customer_id):
    """All requests for the watches of ONE customer (newest first)."""
    return fetch_all(REQUEST_SELECT + " WHERE w.customer_id = ? ORDER BY sr.created_at DESC",
                     (customer_id,))


def get_customer_request(request_id, customer_id):
    """One request, but ONLY if it belongs to this customer (access control)."""
    return fetch_one(REQUEST_SELECT + " WHERE sr.request_id = ? AND w.customer_id = ?",
                     (request_id, customer_id))


def get_technician_requests(technician_id, active_only=False):
    """Requests assigned to ONE technician."""
    query = REQUEST_SELECT + " WHERE sr.technician_id = ?"
    if active_only:
        query += " AND sr.status NOT IN ('Completed', 'Delivered')"
    return fetch_all(query + " ORDER BY sr.expected_completion_date, sr.request_id",
                     (technician_id,))


def get_technician_request(request_id, technician_id):
    """One request, but ONLY if it is assigned to this technician."""
    return fetch_one(REQUEST_SELECT + " WHERE sr.request_id = ? AND sr.technician_id = ?",
                     (request_id, technician_id))


def get_all_requests(status=None):
    """Admin: every request, optionally filtered by status."""
    if status and status != "All":
        return fetch_all(REQUEST_SELECT + " WHERE sr.status = ? ORDER BY sr.created_at DESC",
                         (status,))
    return fetch_all(REQUEST_SELECT + " ORDER BY sr.created_at DESC")


def get_request(request_id):
    """Admin: one request by id."""
    return fetch_one(REQUEST_SELECT + " WHERE sr.request_id = ?", (request_id,))


def get_status_history(request_id):
    """Timeline rows for one request (oldest first)."""
    return fetch_all(
        """SELECT ru.update_id, ru.old_status, ru.new_status, ru.note, ru.updated_at,
                  u.full_name AS updated_by_name, u.role AS updated_by_role
           FROM repair_updates ru
           JOIN users u ON u.user_id = ru.updated_by
           WHERE ru.request_id = ?
           ORDER BY ru.updated_at, ru.update_id""",
        (request_id,),
    )


# ---------------------------------------------------------------------
# Writing requests
# ---------------------------------------------------------------------
def create_service_request(customer_id, watch_id, issue_type, description, image_path):
    """Customer: create a new repair request.

    Steps (one transaction):
      1. check that the watch belongs to this customer
      2. calculate the preliminary diagnosis and estimated cost
      3. INSERT into service_requests
      4. INSERT the first history row into repair_updates
    Returns (True, request_id) or (False, error message).
    """
    watch = fetch_one("SELECT watch_id FROM watches WHERE watch_id = ? AND customer_id = ?",
                      (watch_id, customer_id))
    if watch is None:
        return False, "You can only raise requests for your own watches."

    result = get_preliminary_diagnosis(issue_type, watch_id)
    expected_date = date.today() + timedelta(days=int(result["estimated_days"]))

    with transaction() as cursor:
        cursor.execute(
            """INSERT INTO service_requests
                   (watch_id, issue_type, issue_description, image_path,
                    possible_problem, recommended_service, estimated_cost,
                    warranty_covered, status, expected_completion_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Request Submitted', ?)""",
            (watch_id, issue_type, description.strip() or None, image_path,
             result["possible_problem"], result["recommended_service"],
             result["estimated_cost"], int(bool(result["warranty_covered"])), expected_date),
        )
        request_id = cursor.lastrowid
        cursor.execute(
            """INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by)
               VALUES (?, NULL, 'Request Submitted', ?, ?)""",
            (request_id, "Request created by customer", customer_id),
        )
    return True, request_id


def assign_technician(request_id, technician_id, expected_date, admin_user_id):
    """Admin: assign (or re-assign) a technician and set the expected date."""
    with transaction() as cursor:
        cursor.execute("SELECT status, technician_id FROM service_requests "
                       "WHERE request_id = ?", (request_id,))
        request = cursor.fetchone()
        if request is None:
            return False, "Request not found."
        if request["status"] in ("Completed", "Delivered"):
            return False, "Cannot assign a technician to a finished request."

        cursor.execute("""SELECT u.full_name FROM technicians t
                          JOIN users u ON u.user_id = t.user_id
                          WHERE t.technician_id = ? AND u.is_active = 1""",
                       (technician_id,))
        tech = cursor.fetchone()
        if tech is None:
            return False, "Technician not found or inactive."

        old_status = request["status"]
        new_status = "Assigned" if old_status == "Request Submitted" else old_status
        cursor.execute(
            """UPDATE service_requests
               SET technician_id = ?, expected_completion_date = ?, status = ?,
                   updated_at = DATETIME('now', 'localtime')
               WHERE request_id = ?""",
            (technician_id, expected_date, new_status, request_id),
        )
        action = "Assigned" if request["technician_id"] is None else "Re-assigned"
        cursor.execute(
            """INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by)
               VALUES (?, ?, ?, ?, ?)""",
            (request_id, old_status, new_status, f"{action} to {tech['full_name']}",
             admin_user_id),
        )
    return True, f"Request #{request_id} assigned to {tech['full_name']}."


def update_status(request_id, new_status, user, note=""):
    """Technician (own requests only) or admin: move a request to a new status."""
    if user["role"] not in ("technician", "admin"):
        return False, "Only technicians and admins can change the status."

    with transaction() as cursor:
        cursor.execute("""SELECT status, technician_id, completion_notes
                          FROM service_requests WHERE request_id = ?""",
                       (request_id,))
        request = cursor.fetchone()
        if request is None:
            return False, "Request not found."
        # A technician may only update requests assigned to them
        if user["role"] == "technician" and request["technician_id"] != user["technician_id"]:
            return False, "You can only update requests assigned to you."
        if not is_valid_transition(request["status"], new_status):
            return False, f"Cannot change status from '{request['status']}' to '{new_status}'."
        if new_status == "Completed" and not (request["completion_notes"] or "").strip():
            return False, "Please save completion notes before marking the repair Completed."

        if new_status == "Completed":
            cursor.execute(
                """UPDATE service_requests
                   SET status = ?, completed_at = DATETIME('now', 'localtime'),
                       updated_at = DATETIME('now', 'localtime')
                   WHERE request_id = ?""",
                (new_status, request_id),
            )
        else:
            cursor.execute(
                """UPDATE service_requests
                   SET status = ?, updated_at = DATETIME('now', 'localtime')
                   WHERE request_id = ?""",
                (new_status, request_id),
            )
        cursor.execute(
            """INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by)
               VALUES (?, ?, ?, ?, ?)""",
            (request_id, request["status"], new_status, note.strip() or None, user["user_id"]),
        )
    return True, f"Status changed to '{new_status}'."


def save_technician_notes(request_id, technician_id, diagnosis_notes, completion_notes):
    """Technician: save diagnosis notes and completion notes for an assigned request."""
    with transaction() as cursor:
        cursor.execute(
            """UPDATE service_requests
               SET diagnosis_notes = ?, completion_notes = ?,
                   updated_at = DATETIME('now', 'localtime')
               WHERE request_id = ? AND technician_id = ?""",
            (diagnosis_notes.strip() or None, completion_notes.strip() or None,
             request_id, technician_id),
        )
        if cursor.rowcount == 0:
            # rowcount is 0 if the request is not assigned to this technician
            # OR if the notes did not change - check which one it is
            cursor.execute("SELECT 1 FROM service_requests WHERE request_id = ? "
                           "AND technician_id = ?", (request_id, technician_id))
            if cursor.fetchone() is None:
                return False, "You can only edit requests assigned to you."
    return True, "Notes saved."


# ---------------------------------------------------------------------
# User-interface helpers for tracking
# ---------------------------------------------------------------------
def show_progress_tracker(current_status, request_id=None):
    """Draw the six workflow steps: done = green tick, current = orange, future = grey.

    "Waiting for Parts" is an optional side-step. It is only ticked if the
    request really went through it (checked in the repair_updates history).
    """
    visited = set()
    if request_id is not None:
        visited = {row["new_status"] for row in get_status_history(request_id)}
    current_index = STATUS_FLOW.index(current_status)
    columns = st.columns(len(STATUS_FLOW))
    for i, (col, step) in enumerate(zip(columns, STATUS_FLOW)):
        if step == current_status:
            icon, colour = "🔶", "#fd7e14"
        elif step == "Waiting for Parts" and i < current_index and step not in visited:
            icon, colour = "➖", "#adb5bd"          # skipped: no parts were needed
        elif i < current_index:
            icon, colour = "✅", "#198754"
        else:
            icon, colour = "⚪", "#adb5bd"
        col.markdown(
            f"<div style='text-align:center;'><div style='font-size:1.6rem;'>{icon}</div>"
            f"<div style='color:{colour}; font-weight:600; font-size:0.85rem;'>{step}</div></div>",
            unsafe_allow_html=True,
        )
    # Waiting for Parts is a side-step, so the bar uses the "Under Repair" position
    progress_index = 2 if current_status == "Waiting for Parts" else current_index
    st.progress(progress_index / (len(STATUS_FLOW) - 1))


def show_status_history(request_id):
    """Show the full history table from repair_updates."""
    history = get_status_history(request_id)
    if not history:
        st.info("No status updates yet.")
        return
    for row in history:
        st.markdown(
            f"{status_badge(row['new_status'])} &nbsp; **{format_datetime(row['updated_at'])}** "
            f"— by {row['updated_by_name']} ({row['updated_by_role']})"
            + (f"<br><span style='color:#555;'>📝 {row['note']}</span>" if row["note"] else ""),
            unsafe_allow_html=True,
        )


def requests_to_dataframe(requests, columns):
    """Turn a list of request dicts into a table with friendly column names."""
    labels = {
        "request_id": "Request #", "customer_name": "Customer", "brand": "Brand",
        "model": "Model", "serial_number": "Serial No.", "issue_type": "Issue",
        "status": "Status", "technician_name": "Technician",
        "estimated_cost": "Estimated (₹)", "final_cost": "Final (₹)",
        "expected_completion_date": "Expected By", "created_at": "Created",
        "delay_level": "Delay Warning", "delay_reason": "Reason",
        "completed_at": "Completed On", "warranty_covered": "Warranty Covered",
    }
    df = pd.DataFrame(requests, columns=columns) if requests else pd.DataFrame(columns=columns)
    if "warranty_covered" in df.columns:
        df["warranty_covered"] = df["warranty_covered"].map(lambda v: "Yes" if v else "No")
    if "technician_name" in df.columns:
        df["technician_name"] = df["technician_name"].fillna("Not assigned")
    return df.rename(columns=labels)
