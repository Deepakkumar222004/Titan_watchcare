"""
modules/technician_dashboard.py
-------------------------------
Everything a TECHNICIAN can see and do.

Pages: Dashboard, Assigned Requests, Spare Parts Lookup, Service History

Access control: every query uses the logged-in technician's technician_id,
so a technician only sees and updates requests assigned to them.
"""

import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

from modules.auth import require_role
from modules.delay_detection import add_delay_info
from modules.repair_tracking import (get_next_statuses, get_technician_request,
                                     get_technician_requests, requests_to_dataframe,
                                     save_technician_notes, show_progress_tracker,
                                     show_status_history, update_status)
from modules.spare_parts import (get_all_parts, get_compatible_parts, get_parts_for_request,
                                 is_part_compatible, record_part_usage, remove_part_usage)
from modules.utils import (format_currency, format_date, get_image_full_path, page_header,
                           show_badge, show_result)

TECHNICIAN_PAGES = ["Dashboard", "Assigned Requests", "Spare Parts Lookup", "Service History"]


def show_technician_dashboard():
    """Entry point called by app.py for technicians."""
    user = require_role("technician")
    if user.get("technician_id") is None:
        st.error("Your technician profile is missing. Please contact the admin.")
        st.stop()
    page = st.sidebar.radio("Navigation", TECHNICIAN_PAGES, key="technician_page")

    if page == "Dashboard":
        page_dashboard(user)
    elif page == "Assigned Requests":
        page_assigned_requests(user)
    elif page == "Spare Parts Lookup":
        page_parts_lookup()
    elif page == "Service History":
        page_service_history(user)


def parts_table(parts):
    """Spare parts list -> friendly table."""
    df = pd.DataFrame(parts)[["part_code", "part_name", "compatible_model",
                              "quantity_available", "minimum_stock_level", "unit_price",
                              "stock_status"]]
    df.columns = ["Part ID", "Part Name", "Compatible Model", "Qty", "Min Level",
                  "Price (₹)", "Stock Status"]
    return df


def page_dashboard(user):
    page_header(f"Technician Dashboard – {user['full_name']}", "Your assigned work")
    if st.button("🔄 Refresh data"):
        st.rerun()

    all_jobs = add_delay_info(get_technician_requests(user["technician_id"]))
    active = [r for r in all_jobs if r["status"] not in ("Completed", "Delivered")]
    today = date.today()
    finished_this_month = [r for r in all_jobs if r["completed_at"]
                           and r["completed_at"].month == today.month
                           and r["completed_at"].year == today.year]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Jobs", len(active))
    c2.metric("Waiting for Parts", sum(1 for r in active if r["status"] == "Waiting for Parts"))
    c3.metric("Delayed / At Risk", sum(1 for r in active if r["delay_level"] != "Normal"))
    c4.metric("Completed This Month", len(finished_this_month))

    st.subheader("My active jobs")
    if active:
        df = requests_to_dataframe(active, ["request_id", "customer_name", "brand", "model",
                                            "issue_type", "status",
                                            "expected_completion_date", "delay_level",
                                            "delay_reason"])
        st.dataframe(df, hide_index=True, width="stretch")
    else:
        st.success("No active jobs. Great work!")


def page_assigned_requests(user):
    page_header("Assigned Requests", "View details, add notes, update status and record parts")
    show_finished = st.checkbox("Also show completed / delivered requests")
    jobs = get_technician_requests(user["technician_id"], active_only=not show_finished)
    if not jobs:
        st.info("No requests are assigned to you right now.")
        return

    # Label without the status, so the selection stays the same after a status update
    options = {f"#{r['request_id']} – {r['customer_name']} – {r['brand']} {r['model']} "
               f"– {r['issue_type']}": r["request_id"] for r in jobs}
    request_id = options[st.selectbox("Select request", list(options.keys()),
                                      key="technician_request")]

    req = get_technician_request(request_id, user["technician_id"])   # ownership check
    if req is None:
        st.error("This request is not assigned to you.")
        return
    req = add_delay_info([req])[0]

    show_progress_tracker(req["status"], req["request_id"])
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Customer**")
        st.write(req["customer_name"])
        st.caption(f"📞 {req['customer_phone']}  ·  ✉️ {req['customer_email']}")
    with c2:
        st.markdown("**Watch**")
        st.write(f"{req['brand']} {req['model']}")
        st.caption(f"Serial: {req['serial_number']}")
    with c3:
        show_badge("Status", req["status"])
        show_badge("Delay check", req["delay_level"])
        st.caption(f"{req['delay_reason']} Expected by {format_date(req['expected_completion_date'])}.")

    with st.container(border=True):
        st.markdown(f"**Reported issue:** {req['issue_type']}")
        st.markdown(f"**Customer description:** {req['issue_description'] or '-'}")
        st.markdown(f"**Preliminary diagnosis:** {req['possible_problem']} → "
                    f"{req['recommended_service']} "
                    f"(estimate {format_currency(req['estimated_cost'])}"
                    + (", warranty covered" if req["warranty_covered"] else "") + ")")
        image_file = get_image_full_path(req["image_path"])
        if image_file:
            st.image(image_file, caption="Photo uploaded by customer", width=280)
        else:
            st.caption("No photo uploaded.")

    notes_tab, status_tab, parts_tab, history_tab = st.tabs(
        ["📝 Diagnosis & Completion Notes", "🔄 Update Status", "🔩 Spare Parts", "📜 History"])

    # ---- Notes ----
    with notes_tab:
        with st.form("notes_form"):
            diagnosis_notes = st.text_area("Diagnosis notes", value=req["diagnosis_notes"] or "",
                                           placeholder="What did you find after inspection?")
            completion_notes = st.text_area("Repair completion notes",
                                            value=req["completion_notes"] or "",
                                            placeholder="What work was done? (required before Completed)")
            if st.form_submit_button("Save notes", type="primary"):
                ok, msg = save_technician_notes(req["request_id"], user["technician_id"],
                                                diagnosis_notes, completion_notes)
                show_result(ok, msg)

    # ---- Status ----
    with status_tab:
        next_statuses = get_next_statuses(req["status"])
        if not next_statuses:
            st.info("This repair is finished. No further status changes.")
        else:
            with st.form("status_form"):
                new_status = st.selectbox("Move to status", next_statuses)
                note = st.text_input("Note for the customer (optional)")
                if st.form_submit_button("Update status", type="primary"):
                    try:
                        ok, msg = update_status(req["request_id"], new_status, user, note)
                    except sqlite3.Error as err:
                        ok, msg = False, f"Database error: {err}"
                    show_result(ok, msg)

    # ---- Parts ----
    with parts_tab:
        used = get_parts_for_request(req["request_id"])
        st.markdown("**Parts recorded for this repair**")
        if used:
            for p in used:
                cols = st.columns([4, 1, 2, 2])
                cols[0].write(f"{p['part_code']} – {p['part_name']}")
                cols[1].write(f"× {p['quantity_used']}")
                cols[2].write(format_currency(p["line_total"]))
                if req["status"] not in ("Completed", "Delivered"):
                    if cols[3].button("Remove", key=f"rm_{p['repair_part_id']}"):
                        ok, msg = remove_part_usage(p["repair_part_id"], user["technician_id"])
                        show_result(ok, msg)
        else:
            st.caption("No parts recorded yet.")

        compatible = get_compatible_parts(req["brand"], req["model"])
        st.markdown(f"**Compatible parts for {req['brand']} {req['model']}**")
        if compatible:
            st.dataframe(parts_table(compatible), hide_index=True, width="stretch")
        if req["status"] in ("Completed", "Delivered"):
            st.caption("Parts cannot be changed for a finished repair.")
        elif compatible:
            with st.form("add_part_form"):
                part_options = {f"{p['part_code']} – {p['part_name']} (stock {p['quantity_available']})":
                                p["part_id"] for p in compatible}
                part_label = st.selectbox("Part used", list(part_options.keys()))
                quantity = st.number_input("Quantity", min_value=1, max_value=50, value=1, step=1)
                if st.form_submit_button("Record part usage", type="primary"):
                    ok, msg = record_part_usage(req["request_id"], part_options[part_label],
                                                quantity, user["user_id"], user["technician_id"])
                    show_result(ok, msg)

    with history_tab:
        show_status_history(req["request_id"])


def page_parts_lookup():
    page_header("Spare Parts Lookup", "Check stock and find parts compatible with a watch")
    parts = get_all_parts()
    c1, c2 = st.columns(2)
    brand = c1.text_input("Watch brand", placeholder="e.g. Titan")
    model = c2.text_input("Watch model", placeholder="e.g. Edge Ceramic")
    if brand.strip() or model.strip():
        parts = [p for p in parts if is_part_compatible(p["compatible_model"], brand, model)]
        st.caption(f"{len(parts)} compatible part(s) found (includes 'All Models' parts).")
    if parts:
        st.dataframe(parts_table(parts), hide_index=True, width="stretch")
    else:
        st.info("No matching parts.")


def page_service_history(user):
    page_header("My Service History", "Repairs you have completed")
    finished = [r for r in get_technician_requests(user["technician_id"])
                if r["status"] in ("Completed", "Delivered")]
    if not finished:
        st.info("No completed repairs yet.")
        return
    st.metric("Total repairs completed", len(finished))
    df = requests_to_dataframe(finished, ["request_id", "customer_name", "brand", "model",
                                          "issue_type", "status", "completed_at"])
    st.dataframe(df, hide_index=True, width="stretch")
