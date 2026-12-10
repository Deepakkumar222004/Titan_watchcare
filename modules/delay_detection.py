"""
modules/delay_detection.py
--------------------------
Predictive repair delay detection using SIMPLE RULES (no machine learning).

The function assess_delay() looks at four things:

    1. current repair status
    2. expected completion date
    3. technician workload (active jobs vs. the technician's maximum)
    4. spare-parts availability (status "Waiting for Parts")

and returns one of three warning levels with a reason:

    "Normal"           - everything is on track
    "Potential Delay"  - a risk has been noticed
    "Delayed"          - the expected completion date has already passed

The rules are checked from top to bottom; the FIRST rule that matches wins.

    Rule 1  Completed / Delivered                       -> Normal
    Rule 2  today is after the expected date            -> Delayed
    Rule 3  status is "Waiting for Parts"               -> Potential Delay
    Rule 4  not assigned for 2 or more days             -> Potential Delay
    Rule 5  technician active jobs >= their maximum     -> Potential Delay
    Rule 6  due within 1 day but repair not started yet -> Potential Delay
    Otherwise                                           -> Normal
"""

from datetime import date, datetime

from modules.db_connection import fetch_all

UNASSIGNED_WARNING_DAYS = 2   # Rule 4
DUE_SOON_DAYS = 1             # Rule 6


def _to_date(value):
    """Convert a datetime or ISO string to a date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        return date.fromisoformat(value[:10])
    return value


def assess_delay(status, expected_date, created_at, active_jobs=0,
                 max_jobs=5, today=None):
    """Return (level, reason) for one service request.

    This function does not use the database, so it is easy to test.
    """
    today = today or date.today()
    expected_date = _to_date(expected_date)
    created_date = _to_date(created_at)

    # Rule 1: finished work is never delayed
    if status in ("Completed", "Delivered"):
        return "Normal", "Repair is finished."

    # Rule 2: the promised date has passed
    if expected_date and today > expected_date:
        days_late = (today - expected_date).days
        return "Delayed", f"Expected completion date passed {days_late} day(s) ago."

    # Rule 3: spare parts are not available
    if status == "Waiting for Parts":
        return "Potential Delay", "Repair is waiting for spare parts."

    # Rule 4: nobody has been assigned yet
    if status == "Request Submitted" and created_date:
        waiting_days = (today - created_date).days
        if waiting_days >= UNASSIGNED_WARNING_DAYS:
            return "Potential Delay", f"Not assigned to a technician for {waiting_days} day(s)."

    # Rule 5: technician is overloaded
    if status != "Request Submitted" and active_jobs >= max_jobs:
        return "Potential Delay", (f"Technician has {active_jobs} active jobs "
                                   f"(limit {max_jobs}).")

    # Rule 6: due very soon but work has not started
    if expected_date and status in ("Request Submitted", "Assigned"):
        if (expected_date - today).days <= DUE_SOON_DAYS:
            return "Potential Delay", "Due within 1 day but the repair has not started."

    return "Normal", "On track."


def get_technician_workloads():
    """Return {technician_id: {"active_jobs": n, "max_jobs": m}} for all technicians."""
    rows = fetch_all(
        """SELECT t.technician_id, t.max_active_jobs,
                  COUNT(sr.request_id) AS active_jobs
           FROM technicians t
           LEFT JOIN service_requests sr
                  ON sr.technician_id = t.technician_id
                 AND sr.status NOT IN ('Completed', 'Delivered')
           GROUP BY t.technician_id, t.max_active_jobs"""
    )
    return {r["technician_id"]: {"active_jobs": r["active_jobs"],
                                 "max_jobs": r["max_active_jobs"]} for r in rows}


def add_delay_info(requests):
    """Add 'delay_level' and 'delay_reason' keys to a list of request dicts.

    Each dict must contain: status, expected_completion_date, created_at,
    technician_id.
    """
    workloads = get_technician_workloads()
    for req in requests:
        load = workloads.get(req.get("technician_id"), {"active_jobs": 0, "max_jobs": 5})
        level, reason = assess_delay(
            req["status"], req["expected_completion_date"], req["created_at"],
            load["active_jobs"], load["max_jobs"],
        )
        req["delay_level"] = level
        req["delay_reason"] = reason
    return requests
