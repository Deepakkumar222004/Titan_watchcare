"""
modules/customer_dashboard.py
-----------------------------
Everything a CUSTOMER can see and do.

Pages: Dashboard, My Watches, New Repair Request, Track Repair,
       Warranty, Service History

Access control: every database query here filters by the logged-in
customer's user_id, so a customer can never see another customer's data.
"""

import os
import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

from modules.auth import require_role
from modules.cost_estimation import COST_DISCLAIMER
from modules.db_connection import execute, fetch_all, fetch_one
from modules.delay_detection import add_delay_info
from modules.diagnosis import DIAGNOSIS_DISCLAIMER, get_preliminary_diagnosis
from modules.repair_tracking import (create_service_request, get_customer_request,
                                     get_customer_requests, requests_to_dataframe,
                                     show_progress_tracker, show_status_history)
from modules.spare_parts import get_parts_for_request
from modules.utils import (ISSUE_TYPES, format_currency, format_date, get_image_full_path,
                           page_header, save_uploaded_image, show_badge, show_result,
                           status_badge,
                           validate_image_file, validate_required, validate_serial_number)
from modules.warranty import get_customer_warranties

CUSTOMER_PAGES = ["Dashboard", "My Watches", "New Repair Request", "Track Repair",
                  "Warranty", "Service History"]


# =====================================================================
# Database functions for watches (customer-owned)
# =====================================================================
def get_customer_watches(customer_id):
    """All watches that belong to one customer."""
    return fetch_all(
        """SELECT watch_id, brand, model, serial_number, purchase_date, created_at
           FROM watches WHERE customer_id = ? ORDER BY watch_id""",
        (customer_id,),
    )


def add_watch(customer_id, brand, model, serial_number, purchase_date):
    """Register a new watch for this customer."""
    ok, msg = validate_required({"Brand": brand, "Model": model,
                                 "Serial number": serial_number})
    if not ok:
        return False, msg
    ok, msg = validate_serial_number(serial_number)
    if not ok:
        return False, msg
    if purchase_date > date.today():
        return False, "Purchase date cannot be in the future."
    try:
        execute(
            """INSERT INTO watches (customer_id, brand, model, serial_number, purchase_date)
               VALUES (?, ?, ?, ?, ?)""",
            (customer_id, brand.strip(), model.strip(), serial_number.strip().upper(),
             purchase_date),
        )
        return True, f"Watch {brand} {model} registered successfully."
    except sqlite3.IntegrityError as err:
        if "UNIQUE constraint failed" in str(err):
            return False, "This serial number is already registered."
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def update_watch(customer_id, watch_id, brand, model, purchase_date):
    """Edit a watch. 'AND customer_id = ?' makes sure it is the customer's own watch."""
    ok, msg = validate_required({"Brand": brand, "Model": model})
    if not ok:
        return False, msg
    if purchase_date > date.today():
        return False, "Purchase date cannot be in the future."
    execute(
        """UPDATE watches SET brand = ?, model = ?, purchase_date = ?
           WHERE watch_id = ? AND customer_id = ?""",
        (brand.strip(), model.strip(), purchase_date, watch_id, customer_id),
    )
    return True, "Watch details updated."


def delete_watch(customer_id, watch_id):
    """Delete a watch only if it has no service requests (to protect history)."""
    used = fetch_one("SELECT COUNT(*) AS n FROM service_requests WHERE watch_id = ?",
                     (watch_id,))
    if used["n"] > 0:
        return False, "This watch has service history, so it cannot be deleted."
    result = execute("DELETE FROM watches WHERE watch_id = ? AND customer_id = ?",
                     (watch_id, customer_id))
    if result["rows"] == 0:
        return False, "Watch not found."
    return True, "Watch deleted."


# =====================================================================
# Pages
# =====================================================================
def show_customer_dashboard():
    """Entry point called by app.py for customers."""
    user = require_role("customer")
    page = st.sidebar.radio("Navigation", CUSTOMER_PAGES, key="customer_page")

    if page == "Dashboard":
        page_dashboard(user)
    elif page == "My Watches":
        page_my_watches(user)
    elif page == "New Repair Request":
        page_new_request(user)
    elif page == "Track Repair":
        page_track_repair(user)
    elif page == "Warranty":
        page_warranty(user)
    elif page == "Service History":
        page_service_history(user)


def page_dashboard(user):
    page_header(f"Welcome, {user['full_name']} 👋", "Your watches and repairs at a glance")
    if st.button("🔄 Refresh data"):
        st.rerun()

    watches = get_customer_watches(user["user_id"])
    requests = add_delay_info(get_customer_requests(user["user_id"]))
    warranties = get_customer_warranties(user["user_id"])
    active = [r for r in requests if r["status"] not in ("Completed", "Delivered")]
    finished = [r for r in requests if r["status"] in ("Completed", "Delivered")]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("My Watches", len(watches))
    c2.metric("Active Repairs", len(active))
    c3.metric("Completed Repairs", len(finished))
    c4.metric("Active Warranties", sum(1 for w in warranties if w["warranty_status"] == "Active"))

    st.subheader("Active repair requests")
    if active:
        df = requests_to_dataframe(active, ["request_id", "brand", "model", "issue_type",
                                            "status", "expected_completion_date",
                                            "delay_level"])
        st.dataframe(df, hide_index=True, width="stretch")
    else:
        st.info("You have no active repair requests.")

    if not watches:
        st.warning("You have not registered any watches yet. Go to **My Watches** to add one.")


def page_my_watches(user):
    page_header("My Watches", "Add and manage your registered watches")

    with st.expander("➕ Register a new watch", expanded=False):
        with st.form("add_watch_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            brand = c1.text_input("Brand", placeholder="e.g. Titan")
            model = c2.text_input("Model", placeholder="e.g. Edge Ceramic")
            serial = c1.text_input("Serial number", placeholder="e.g. TE-123456")
            purchase_date = c2.date_input("Purchase date", value=date.today(),
                                          max_value=date.today())
            if st.form_submit_button("Save watch", type="primary"):
                ok, msg = add_watch(user["user_id"], brand, model, serial, purchase_date)
                (st.success if ok else st.error)(msg)

    watches = get_customer_watches(user["user_id"])
    if not watches:
        st.info("No watches registered yet.")
        return

    df = pd.DataFrame(watches)[["watch_id", "brand", "model", "serial_number", "purchase_date"]]
    df.columns = ["Watch ID", "Brand", "Model", "Serial No.", "Purchase Date"]
    st.dataframe(df, hide_index=True, width="stretch")

    st.subheader("Edit or delete a watch")
    options = {f"#{w['watch_id']} – {w['brand']} {w['model']} ({w['serial_number']})": w
               for w in watches}
    selected = options[st.selectbox("Select watch", list(options.keys()),
                                    key="customer_edit_watch")]
    with st.form("edit_watch_form"):
        c1, c2, c3 = st.columns(3)
        brand = c1.text_input("Brand", value=selected["brand"])
        model = c2.text_input("Model", value=selected["model"])
        purchase_date = c3.date_input("Purchase date", value=selected["purchase_date"],
                                      max_value=date.today())
        b1, b2 = st.columns(2)
        save = b1.form_submit_button("Update watch", type="primary")
        delete = b2.form_submit_button("Delete watch")
    if save:
        ok, msg = update_watch(user["user_id"], selected["watch_id"], brand, model, purchase_date)
        show_result(ok, msg)
    if delete:
        ok, msg = delete_watch(user["user_id"], selected["watch_id"])
        (st.success if ok else st.error)(msg)


def show_diagnosis_card(result):
    """Display the rule-based diagnosis result."""
    with st.container(border=True):
        st.markdown("#### 🔍 Preliminary Diagnosis (rule-based)")
        st.markdown(f"**Possible problem:** {result['possible_problem']}")
        st.markdown(f"**Explanation:** {result['explanation']}")
        st.markdown(f"**Recommended service:** {result['recommended_service']} "
                    f"(about {result['estimated_days']} day(s))")
        c1, c2, c3 = st.columns(3)
        c1.metric("Estimated service cost", format_currency(result["estimated_cost"]))
        c2.metric("Warranty status", result["warranty_status"])
        c3.metric("Estimated amount payable", format_currency(result["payable_amount"]))
        if result["warranty_covered"]:
            st.success("This issue is normally covered by your active warranty "
                       "(subject to technician inspection).")
        st.caption(f"⚠️ {DIAGNOSIS_DISCLAIMER} {COST_DISCLAIMER}")


def page_new_request(user):
    page_header("New Repair Request", "Select your watch and the problem")
    watches = get_customer_watches(user["user_id"])
    if not watches:
        st.warning("Please register a watch in **My Watches** first.")
        return

    options = {f"{w['brand']} {w['model']} ({w['serial_number']})": w["watch_id"]
               for w in watches}
    # These two widgets are OUTSIDE the form so the diagnosis updates immediately
    watch_label = st.selectbox("Watch", list(options.keys()))
    issue_type = st.selectbox("What is the problem?", ISSUE_TYPES)
    watch_id = options[watch_label]

    show_diagnosis_card(get_preliminary_diagnosis(issue_type, watch_id))

    with st.form("new_request_form", clear_on_submit=True):
        description = st.text_area("Describe the problem (optional)", max_chars=1000,
                                   placeholder="e.g. The watch stopped two days ago")
        image = st.file_uploader("Upload a photo of the watch (optional, JPG/PNG, max 5 MB)",
                                 type=["jpg", "jpeg", "png"])
        st.caption("The photo helps the technician. It is stored for reference only "
                   "and is not analysed automatically.")
        submitted = st.form_submit_button("Submit repair request", type="primary")

    if submitted:
        ok, msg = validate_image_file(image)
        if not ok:
            st.error(msg)
            return
        image_path = save_uploaded_image(image) if image else None
        try:
            ok, result = create_service_request(user["user_id"], watch_id, issue_type,
                                                description, image_path)
        except sqlite3.Error as err:
            ok, result = False, f"Database error: {err}"
        if ok:
            st.success(f"Repair request #{result} submitted successfully! "
                       "Track it from the **Track Repair** page.")
        else:
            if image_path:   # remove the saved image because the request failed
                full = get_image_full_path(image_path)
                if full:
                    os.remove(full)
            st.error(result)


def page_track_repair(user):
    page_header("Track Repair", "See the live status of your repair requests")
    if st.button("🔄 Refresh status"):
        st.rerun()
    requests = get_customer_requests(user["user_id"])
    if not requests:
        st.info("You have not raised any repair requests yet.")
        return

    # The label must NOT contain the status: if the label changed after a status
    # update, Streamlit would forget which request was selected.
    options = {f"#{r['request_id']} – {r['brand']} {r['model']} – {r['issue_type']}":
               r["request_id"] for r in requests}
    request_id = options[st.selectbox("Select a request", list(options.keys()),
                                      key="customer_track_request")]

    # Load again with the customer check (access control)
    req = get_customer_request(request_id, user["user_id"])
    if req is None:
        st.error("Request not found.")
        return
    req = add_delay_info([req])[0]

    st.markdown(f"### Request #{req['request_id']}: {req['brand']} {req['model']}")
    show_progress_tracker(req["status"], req["request_id"])

    c1, c2 = st.columns(2)
    with c1:
        show_badge("Current status", req["status"])
        show_badge("Delay check", req["delay_level"])
        st.caption(req["delay_reason"])
        st.markdown(f"**Technician:** {req['technician_name'] or 'Not assigned yet'}")
        st.markdown(f"**Expected completion:** {format_date(req['expected_completion_date'])}")
        st.markdown(f"**Submitted on:** {format_date(req['created_at'])}")
    with c2:
        st.markdown(f"**Issue:** {req['issue_type']}")
        st.markdown(f"**Possible problem:** {req['possible_problem']}")
        st.markdown(f"**Recommended service:** {req['recommended_service']}")
        st.markdown(f"**Estimated cost:** {format_currency(req['estimated_cost'])}"
                    + (" (covered by warranty)" if req["warranty_covered"] else ""))
        st.markdown(f"**Final cost:** {format_currency(req['final_cost'])}")

    if req["diagnosis_notes"]:
        st.info(f"🛠️ **Technician diagnosis:** {req['diagnosis_notes']}")
    if req["completion_notes"]:
        st.success(f"✅ **Completion notes:** {req['completion_notes']}")

    image_file = get_image_full_path(req["image_path"])
    if image_file:
        with st.expander("Uploaded photo"):
            st.image(image_file, width=300)

    st.subheader("Status history")
    show_status_history(req["request_id"])
    st.caption("Status changes are saved in SQLite. Press Refresh to load the latest "
               "updates (the page does not receive push notifications).")


def page_warranty(user):
    page_header("Warranty", "Warranty details and eligibility for your watches")
    rows = get_customer_warranties(user["user_id"])
    if not rows:
        st.info("No watches registered yet.")
        return
    for w in rows:
        with st.container(border=True):
            st.markdown(f"#### ⌚ {w['brand']} {w['model']}  ·  Serial {w['serial_number']}")
            st.markdown(f"**Warranty status:** {status_badge(w['warranty_status'])}",
                        unsafe_allow_html=True)
            if w["warranty_status"] == "Not Registered":
                st.caption("No warranty record has been entered for this watch. "
                           "Please contact the service centre with your invoice.")
                continue
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**Purchase date:** {format_date(w['purchase_date'])}  \n"
                        f"**Store:** {w['purchase_store']}")
            c2.markdown(f"**Warranty start:** {format_date(w['warranty_start_date'])}  \n"
                        f"**Warranty expiry:** {format_date(w['warranty_expiry_date'])}")
            c3.markdown(f"**Invoice no.:** {w['invoice_number']}  \n"
                        f"**Purchase price:** {format_currency(w['purchase_price'])}")
            if w["warranty_status"] == "Active":
                st.success(f"Eligible: {w['days_remaining']} day(s) remaining. Manufacturing "
                           "faults (Watch Not Working, Time Accuracy Problem) can be repaired "
                           "free of charge after inspection. Physical damage, battery, strap "
                           "and water damage are not covered.")
            else:
                st.error("Not eligible: the warranty has expired. Repairs are chargeable.")


def page_service_history(user):
    page_header("Service History", "Your completed and delivered repairs")
    finished = [r for r in get_customer_requests(user["user_id"])
                if r["status"] in ("Completed", "Delivered")]
    if not finished:
        st.info("No completed repairs yet.")
        return
    total = sum(float(r["final_cost"] if r["final_cost"] is not None else 0) for r in finished)
    c1, c2 = st.columns(2)
    c1.metric("Repairs completed", len(finished))
    c2.metric("Total final cost", format_currency(total))

    df = requests_to_dataframe(finished, ["request_id", "brand", "model", "issue_type",
                                          "status", "technician_name", "final_cost",
                                          "completed_at"])
    st.dataframe(df, hide_index=True, width="stretch")

    for r in finished:
        with st.expander(f"#{r['request_id']} – {r['brand']} {r['model']} – {r['issue_type']}"):
            st.markdown(f"**Technician notes:** {r['diagnosis_notes'] or '-'}")
            st.markdown(f"**Completion notes:** {r['completion_notes'] or '-'}")
            parts = get_parts_for_request(r["request_id"])
            if parts:
                pdf = pd.DataFrame(parts)[["part_code", "part_name", "quantity_used",
                                           "unit_price_at_use"]]
                pdf.columns = ["Part Code", "Part", "Qty", "Unit Price (₹)"]
                st.dataframe(pdf, hide_index=True, width="stretch")
            else:
                st.caption("No spare parts used.")
