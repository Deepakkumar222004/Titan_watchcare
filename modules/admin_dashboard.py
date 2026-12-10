"""
modules/admin_dashboard.py
--------------------------
Everything an ADMIN can see and do.

Pages: Dashboard, Service Requests, Delay Monitor, Customers, Technicians,
       Spare Parts, Repair Costs, Warranties, Reports

All numbers and charts are calculated from live SQLite data every time
the page runs (nothing is hard-coded).
"""

from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.auth import create_technician_account, require_role
from modules.cost_estimation import (add_repair_cost, get_all_repair_costs, set_final_cost,
                                     update_repair_cost)
from modules.db_connection import execute, fetch_all, fetch_one
from modules.delay_detection import add_delay_info, get_technician_workloads
from modules.repair_tracking import (assign_technician, get_all_requests, get_next_statuses,
                                     get_request, requests_to_dataframe, show_progress_tracker,
                                     show_status_history, update_status)
from modules.spare_parts import (add_part, adjust_stock, delete_part, get_all_parts,
                                 get_low_stock_parts, get_parts_for_request, update_part)
from modules.utils import (STATUS_FLOW, format_currency, get_image_full_path,
                           page_header, show_badge, show_result, validate_phone,
                           validate_required)
from modules.warranty import delete_warranty, get_all_warranty_records, save_warranty

ADMIN_PAGES = ["Dashboard", "Service Requests", "Delay Monitor", "Customers", "Technicians",
               "Spare Parts", "Repair Costs", "Warranties", "Reports"]

COLOUR_SEQUENCE = ["#0f2a44", "#2f6690", "#3a7ca5", "#81c3d7", "#d9a441", "#c8553d", "#6c757d"]


# =====================================================================
# Database functions used only by the admin
# =====================================================================
def get_dashboard_stats():
    """Counts for the dashboard cards - one small query each."""
    stats = {}
    stats["customers"] = fetch_one("SELECT COUNT(*) AS n FROM users WHERE role = 'customer'")["n"]
    stats["technicians"] = fetch_one("SELECT COUNT(*) AS n FROM technicians")["n"]
    stats["total_requests"] = fetch_one("SELECT COUNT(*) AS n FROM service_requests")["n"]
    stats["active_requests"] = fetch_one(
        "SELECT COUNT(*) AS n FROM service_requests "
        "WHERE status NOT IN ('Completed', 'Delivered')")["n"]
    stats["unassigned"] = fetch_one(
        "SELECT COUNT(*) AS n FROM service_requests WHERE technician_id IS NULL "
        "AND status = 'Request Submitted'")["n"]
    stats["low_stock"] = fetch_one(
        "SELECT COUNT(*) AS n FROM spare_parts "
        "WHERE quantity_available <= minimum_stock_level")["n"]
    stats["revenue"] = fetch_one(
        "SELECT COALESCE(SUM(final_cost), 0) AS total FROM service_requests "
        "WHERE status IN ('Completed', 'Delivered')")["total"]
    return stats


def get_all_customers():
    """Customers with how many watches and requests each one has."""
    return fetch_all(
        """SELECT u.user_id, u.full_name, u.email, u.phone, u.is_active, u.created_at,
                  COUNT(DISTINCT w.watch_id) AS watches,
                  COUNT(DISTINCT sr.request_id) AS requests
           FROM users u
           LEFT JOIN watches w ON w.customer_id = u.user_id
           LEFT JOIN service_requests sr ON sr.watch_id = w.watch_id
           WHERE u.role = 'customer'
           GROUP BY u.user_id, u.full_name, u.email, u.phone, u.is_active, u.created_at
           ORDER BY u.user_id"""
    )


def update_user_details(user_id, full_name, phone, is_active):
    """Admin: edit a customer's or technician's name, phone and active flag."""
    ok, msg = validate_required({"Full name": full_name, "Phone": phone})
    if not ok:
        return False, msg
    ok, msg = validate_phone(phone)
    if not ok:
        return False, msg
    execute("UPDATE users SET full_name = ?, phone = ?, is_active = ? WHERE user_id = ?",
            (full_name.strip(), phone.strip(), int(bool(is_active)), user_id))
    return True, "Details updated."


def get_all_technicians():
    """Technicians with their login details and current workload."""
    rows = fetch_all(
        """SELECT t.technician_id, t.user_id, u.full_name, u.email, u.phone, u.is_active,
                  t.specialization, t.experience_years, t.max_active_jobs, t.is_available
           FROM technicians t
           JOIN users u ON u.user_id = t.user_id
           ORDER BY t.technician_id"""
    )
    workloads = get_technician_workloads()
    for row in rows:
        row["active_jobs"] = workloads.get(row["technician_id"], {}).get("active_jobs", 0)
    return rows


def update_technician_profile(technician_id, specialization, experience_years,
                              max_active_jobs, is_available):
    """Admin: edit the technician-specific fields."""
    if not specialization.strip():
        return False, "Specialization is required."
    execute(
        """UPDATE technicians
           SET specialization = ?, experience_years = ?, max_active_jobs = ?,
               is_available = ?
           WHERE technician_id = ?""",
        (specialization.strip(), int(experience_years), int(max_active_jobs),
         int(bool(is_available)), technician_id),
    )
    return True, "Technician profile updated."


# =====================================================================
# Pages
# =====================================================================
def show_admin_dashboard():
    """Entry point called by app.py for admins."""
    user = require_role("admin")
    page = st.sidebar.radio("Navigation", ADMIN_PAGES, key="admin_page")
    pages = {
        "Dashboard": page_dashboard,
        "Service Requests": page_service_requests,
        "Delay Monitor": page_delay_monitor,
        "Customers": page_customers,
        "Technicians": page_technicians,
        "Spare Parts": page_spare_parts,
        "Repair Costs": page_repair_costs,
        "Warranties": page_warranties,
        "Reports": page_reports,
    }
    pages[page](user)


def page_dashboard(user):
    page_header("Admin Dashboard", "Service centre overview (live from SQLite)")
    if st.button("🔄 Refresh data"):
        st.rerun()

    stats = get_dashboard_stats()
    requests = add_delay_info(get_all_requests())
    delayed = sum(1 for r in requests if r["delay_level"] == "Delayed")
    at_risk = sum(1 for r in requests if r["delay_level"] == "Potential Delay")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Customers", stats["customers"])
    c2.metric("Technicians", stats["technicians"])
    c3.metric("Total Requests", stats["total_requests"])
    c4.metric("Active Requests", stats["active_requests"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Unassigned", stats["unassigned"])
    c2.metric("Delayed / Potential Delay", f"{delayed} / {at_risk}")
    c3.metric("Low-Stock Parts", stats["low_stock"])
    c4.metric("Revenue (completed)", format_currency(stats["revenue"]))

    if requests:
        df = pd.DataFrame(requests)
        left, right = st.columns(2)
        status_counts = (df["status"].value_counts().reindex(STATUS_FLOW, fill_value=0)
                         .reset_index())
        status_counts.columns = ["Status", "Requests"]
        status_fig = px.bar(status_counts, x="Status", y="Requests", title="Requests by Status",
                            color_discrete_sequence=["#2f6690"])
        status_fig.update_yaxes(dtick=1)          # whole numbers only
        left.plotly_chart(status_fig, width="stretch")
        issue_counts = df["issue_type"].value_counts().reset_index()
        issue_counts.columns = ["Issue", "Requests"]
        right.plotly_chart(px.pie(issue_counts, names="Issue", values="Requests",
                                  title="Requests by Issue Type", hole=0.4,
                                  color_discrete_sequence=COLOUR_SEQUENCE),
                           width="stretch")

    low = get_low_stock_parts()
    if low:
        st.warning(f"⚠️ {len(low)} spare part(s) are at or below the minimum stock level: "
                   + ", ".join(f"{p['part_name']} ({p['quantity_available']})" for p in low))


def page_service_requests(user):
    page_header("Service Requests", "View all requests, assign technicians and manage costs")
    status_filter = st.selectbox("Filter by status", ["All"] + STATUS_FLOW)
    requests = add_delay_info(get_all_requests(status_filter))
    if not requests:
        st.info("No requests found.")
        return
    df = requests_to_dataframe(requests, ["request_id", "customer_name", "brand", "model",
                                          "issue_type", "status", "technician_name",
                                          "expected_completion_date", "estimated_cost",
                                          "final_cost", "delay_level"])
    st.dataframe(df, hide_index=True, width="stretch")

    st.divider()
    # Label without the status, so the selection stays the same after an update
    options = {f"#{r['request_id']} – {r['customer_name']} – {r['brand']} {r['model']}":
               r["request_id"] for r in requests}
    request_id = options[st.selectbox("Select a request to manage", list(options.keys()),
                                      key="admin_request")]
    req = add_delay_info([get_request(request_id)])[0]

    show_progress_tracker(req["status"], req["request_id"])
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Customer:** {req['customer_name']}  \n📞 {req['customer_phone']}")
    c2.markdown(f"**Watch:** {req['brand']} {req['model']}  \nSerial {req['serial_number']}")
    with c3:
        show_badge("Delay check", req["delay_level"])
        st.caption(req["delay_reason"])
    st.markdown(f"**Issue:** {req['issue_type']} – {req['issue_description'] or 'no description'}")
    st.markdown(f"**Preliminary diagnosis:** {req['possible_problem']} → "
                f"{req['recommended_service']} · Estimate {format_currency(req['estimated_cost'])}"
                + (" · warranty covered" if req["warranty_covered"] else ""))
    if req["diagnosis_notes"]:
        st.markdown(f"**Technician notes:** {req['diagnosis_notes']}")
    image_file = get_image_full_path(req["image_path"])
    if image_file:
        with st.expander("Customer photo"):
            st.image(image_file, width=280)

    assign_tab, status_tab, cost_tab, parts_tab, history_tab = st.tabs(
        ["👷 Assign Technician", "🔄 Status", "💰 Final Cost", "🔩 Parts Used", "📜 History"])

    with assign_tab:
        if req["status"] in ("Completed", "Delivered"):
            st.info("This request is finished.")
        else:
            techs = [t for t in get_all_technicians() if t["is_active"] and t["is_available"]]
            if not techs:
                st.warning("No active and available technicians.")
            else:
                with st.form("assign_form"):
                    tech_options = {f"{t['full_name']} – {t['specialization']} "
                                    f"({t['active_jobs']}/{t['max_active_jobs']} active jobs)":
                                    t["technician_id"] for t in techs}
                    labels = list(tech_options.keys())
                    current = [i for i, l in enumerate(labels)
                               if tech_options[l] == req["technician_id"]]
                    tech_label = st.selectbox("Technician", labels,
                                              index=current[0] if current else 0)
                    default_date = req["expected_completion_date"] or date.today() + timedelta(days=3)
                    expected = st.date_input("Expected completion date", value=default_date,
                                             min_value=min(default_date, date.today()))
                    if st.form_submit_button("Assign technician", type="primary"):
                        ok, msg = assign_technician(req["request_id"], tech_options[tech_label],
                                                    expected, user["user_id"])
                        show_result(ok, msg)

    with status_tab:
        next_statuses = [s for s in get_next_statuses(req["status"]) if s != "Assigned"]
        if req["status"] == "Request Submitted":
            st.info("Assign a technician first (this sets the status to 'Assigned').")
        elif not next_statuses:
            st.info("No further status changes are possible.")
        else:
            with st.form("admin_status_form"):
                new_status = st.selectbox("Move to status", next_statuses)
                note = st.text_input("Note (optional)", placeholder="e.g. Handed over to customer")
                if st.form_submit_button("Update status", type="primary"):
                    ok, msg = update_status(req["request_id"], new_status, user, note)
                    show_result(ok, msg)

    with cost_tab:
        parts = get_parts_for_request(req["request_id"])
        parts_total = sum(float(p["line_total"]) for p in parts)
        st.markdown(f"Estimated service cost: **{format_currency(req['estimated_cost'])}**  ·  "
                    f"Parts recorded: **{format_currency(parts_total)}**")
        suggested = 0.0 if req["warranty_covered"] else float(req["estimated_cost"]) + parts_total
        with st.form("final_cost_form"):
            final = st.number_input("Final cost (₹)", min_value=0.0, step=50.0,
                                    value=float(req["final_cost"]) if req["final_cost"] is not None
                                    else suggested)
            st.caption("Suggested = service cost + parts (₹0 if covered by warranty).")
            if st.form_submit_button("Save final cost", type="primary"):
                ok, msg = set_final_cost(req["request_id"], final)
                (st.success if ok else st.error)(msg)

    with parts_tab:
        if parts:
            pdf = pd.DataFrame(parts)[["part_code", "part_name", "quantity_used",
                                       "unit_price_at_use", "line_total"]]
            pdf.columns = ["Part ID", "Part", "Qty", "Unit Price (₹)", "Total (₹)"]
            st.dataframe(pdf, hide_index=True, width="stretch")
        else:
            st.caption("No parts recorded.")

    with history_tab:
        show_status_history(req["request_id"])


def page_delay_monitor(user):
    page_header("Delay Monitor", "Rule-based predictive delay detection for active repairs")
    if st.button("🔄 Refresh data"):
        st.rerun()
    active = [r for r in add_delay_info(get_all_requests())
              if r["status"] not in ("Completed", "Delivered")]
    c1, c2, c3 = st.columns(3)
    c1.metric("🟢 Normal", sum(1 for r in active if r["delay_level"] == "Normal"))
    c2.metric("🟡 Potential Delay", sum(1 for r in active if r["delay_level"] == "Potential Delay"))
    c3.metric("🔴 Delayed", sum(1 for r in active if r["delay_level"] == "Delayed"))

    order = {"Delayed": 0, "Potential Delay": 1, "Normal": 2}
    active.sort(key=lambda r: order[r["delay_level"]])
    if active:
        df = requests_to_dataframe(active, ["request_id", "customer_name", "model", "status",
                                            "technician_name", "expected_completion_date",
                                            "delay_level", "delay_reason"])
        st.dataframe(df, hide_index=True, width="stretch")
    else:
        st.success("No active requests.")

    with st.expander("How is the delay warning calculated?"):
        st.markdown(
            "The rules are checked from top to bottom. The first rule that matches decides the result.\n\n"
            "1. Status is Completed or Delivered → **Normal**\n"
            "2. Today is after the expected completion date → **Delayed**\n"
            "3. Status is *Waiting for Parts* (spare part not available) → **Potential Delay**\n"
            "4. Still *Request Submitted* (not assigned) for 2 or more days → **Potential Delay**\n"
            "5. Technician's active jobs ≥ their maximum allowed jobs → **Potential Delay**\n"
            "6. Due within 1 day but status is still Submitted/Assigned → **Potential Delay**\n"
            "7. Otherwise → **Normal**"
        )


def page_customers(user):
    page_header("Customers", "View and manage customer accounts")
    customers = get_all_customers()
    search = st.text_input("Search by name, email or phone")
    if search:
        s = search.lower()
        customers = [c for c in customers if s in c["full_name"].lower()
                     or s in c["email"].lower() or s in c["phone"]]
    if not customers:
        st.info("No customers found.")
        return
    df = pd.DataFrame(customers)[["user_id", "full_name", "email", "phone", "watches",
                                  "requests", "is_active"]]
    df["is_active"] = df["is_active"].map(lambda v: "Active" if v else "Deactivated")
    df.columns = ["User ID", "Name", "Email", "Phone", "Watches", "Requests", "Account"]
    st.dataframe(df, hide_index=True, width="stretch")

    st.subheader("Edit customer")
    options = {f"#{c['user_id']} – {c['full_name']} ({c['email']})": c for c in customers}
    c = options[st.selectbox("Select customer", list(options.keys()), key="admin_customer")]
    with st.form("edit_customer_form"):
        name = st.text_input("Full name", value=c["full_name"])
        phone = st.text_input("Phone", value=c["phone"])
        active = st.checkbox("Account active (unticked = cannot log in)", value=bool(c["is_active"]))
        if st.form_submit_button("Save changes", type="primary"):
            ok, msg = update_user_details(c["user_id"], name, phone, active)
            show_result(ok, msg)
    watches = fetch_all("SELECT brand, model, serial_number, purchase_date FROM watches "
                        "WHERE customer_id = ?", (c["user_id"],))
    if watches:
        st.markdown("**Registered watches**")
        wdf = pd.DataFrame(watches)
        wdf.columns = ["Brand", "Model", "Serial No.", "Purchase Date"]
        st.dataframe(wdf, hide_index=True, width="stretch")


def page_technicians(user):
    page_header("Technicians", "Manage technician accounts and workload")
    techs = get_all_technicians()
    if techs:
        df = pd.DataFrame(techs)[["technician_id", "full_name", "email", "phone",
                                  "specialization", "experience_years", "active_jobs",
                                  "max_active_jobs", "is_available", "is_active"]]
        df["is_available"] = df["is_available"].map(lambda v: "Yes" if v else "No")
        df["is_active"] = df["is_active"].map(lambda v: "Active" if v else "Deactivated")
        df.columns = ["Tech ID", "Name", "Email", "Phone", "Specialization", "Experience (yrs)",
                      "Active Jobs", "Max Jobs", "Available", "Account"]
        st.dataframe(df, hide_index=True, width="stretch")

    add_tab, edit_tab = st.tabs(["➕ Add Technician", "✏️ Edit Technician"])
    with add_tab:
        with st.form("add_tech_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full name")
            email = c2.text_input("Email (login ID)")
            phone = c1.text_input("Phone")
            password = c2.text_input("Temporary password", type="password")
            spec = c1.text_input("Specialization", placeholder="e.g. Movement & Battery")
            exp = c2.number_input("Experience (years)", min_value=0, max_value=50, value=1)
            max_jobs = c1.number_input("Maximum active jobs", min_value=1, max_value=20, value=5)
            if st.form_submit_button("Create technician", type="primary"):
                ok, msg = create_technician_account(name, email, phone, password, spec, exp,
                                                    max_jobs)
                (st.success if ok else st.error)(msg)
    with edit_tab:
        if not techs:
            st.info("No technicians yet.")
            return
        options = {f"#{t['technician_id']} – {t['full_name']}": t for t in techs}
        t = options[st.selectbox("Select technician", list(options.keys()),
                                 key="admin_technician")]
        with st.form("edit_tech_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full name", value=t["full_name"])
            phone = c2.text_input("Phone", value=t["phone"])
            spec = c1.text_input("Specialization", value=t["specialization"])
            exp = c2.number_input("Experience (years)", min_value=0, max_value=50,
                                  value=int(t["experience_years"]))
            max_jobs = c1.number_input("Maximum active jobs", min_value=1, max_value=20,
                                       value=int(t["max_active_jobs"]))
            available = c2.checkbox("Available for new jobs", value=bool(t["is_available"]))
            active = c2.checkbox("Account active", value=bool(t["is_active"]))
            if st.form_submit_button("Save changes", type="primary"):
                ok1, msg1 = update_user_details(t["user_id"], name, phone, active)
                ok2, msg2 = (update_technician_profile(t["technician_id"], spec, exp, max_jobs,
                                                       available) if ok1 else (False, ""))
                if ok1 and ok2:
                    show_result(True, "Technician updated.")
                else:
                    show_result(False, msg1 if not ok1 else msg2)


def page_spare_parts(user):
    page_header("Spare Parts Inventory", "Add, edit, delete and restock parts")
    parts = get_all_parts()
    low = [p for p in parts if p["stock_status"] != "In Stock"]
    if low:
        st.warning(f"⚠️ Low-stock alert: {len(low)} part(s) need restocking.")

    show_low_only = st.checkbox("Show only low-stock / out-of-stock parts")
    shown = low if show_low_only else parts
    if shown:
        df = pd.DataFrame(shown)[["part_code", "part_name", "compatible_model",
                                  "quantity_available", "minimum_stock_level", "unit_price",
                                  "stock_status"]]
        df.columns = ["Part ID", "Part Name", "Compatible Model", "Qty", "Min Level",
                      "Price (₹)", "Stock Status"]
        st.dataframe(df, hide_index=True, width="stretch")

    add_tab, edit_tab, stock_tab, delete_tab = st.tabs(
        ["➕ Add Part", "✏️ Edit Part", "📦 Update Stock", "🗑️ Delete Part"])
    with add_tab:
        with st.form("add_part_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            code = c1.text_input("Part ID / code", placeholder="e.g. SP-013")
            name = c2.text_input("Part name")
            model = c1.text_input("Compatible model", value="All Models",
                                  help="Write 'All Models' or a model name such as 'Titan Edge'")
            price = c2.number_input("Unit price (₹)", min_value=0.0, step=10.0)
            qty = c1.number_input("Quantity", min_value=0, step=1)
            min_level = c2.number_input("Minimum stock level", min_value=0, value=5, step=1)
            if st.form_submit_button("Add part", type="primary"):
                ok, msg = add_part(code, name, model, qty, min_level, price)
                show_result(ok, msg)

    if not parts:
        return
    # Label without the quantity, so the selection stays the same after a stock change
    options = {f"{p['part_code']} – {p['part_name']}": p for p in parts}

    with edit_tab:
        p = options[st.selectbox("Select part to edit", list(options.keys()), key="edit_part_sel")]
        with st.form("edit_part_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Part name", value=p["part_name"])
            model = c2.text_input("Compatible model", value=p["compatible_model"])
            qty = c1.number_input("Quantity", min_value=0, step=1,
                                  value=int(p["quantity_available"]))
            min_level = c2.number_input("Minimum stock level", min_value=0, step=1,
                                        value=int(p["minimum_stock_level"]))
            price = c1.number_input("Unit price (₹)", min_value=0.0, step=10.0,
                                    value=float(p["unit_price"]))
            if st.form_submit_button("Save part", type="primary"):
                ok, msg = update_part(p["part_id"], name, model, qty, min_level, price)
                show_result(ok, msg)

    with stock_tab:
        p = options[st.selectbox("Select part", list(options.keys()), key="stock_part_sel")]
        with st.form("stock_form"):
            change = st.number_input("Change in quantity (positive = add stock, "
                                     "negative = remove)", value=10, step=1)
            if st.form_submit_button("Update stock", type="primary"):
                ok, msg = adjust_stock(p["part_id"], change)
                show_result(ok, msg)

    with delete_tab:
        p = options[st.selectbox("Select part", list(options.keys()), key="delete_part_sel")]
        confirm = st.checkbox(f"Yes, permanently delete {p['part_code']}")
        if st.button("Delete part", type="primary", disabled=not confirm):
            ok, msg = delete_part(p["part_id"])
            show_result(ok, msg)


def page_repair_costs(user):
    page_header("Repair Costs", "Manage the price list used for cost estimation")
    costs = get_all_repair_costs()
    if costs:
        df = pd.DataFrame(costs)[["service_name", "base_cost", "estimated_days", "description"]]
        df.columns = ["Service", "Base Cost (₹)", "Estimated Days", "Description"]
        st.dataframe(df, hide_index=True, width="stretch")
        st.caption("Note: the diagnosis rules link issues to these service names: Battery "
                   "Replacement, Strap Replacement, Glass Replacement, Movement Repair, "
                   "Water Damage Service and General Inspection.")

    edit_tab, add_tab = st.tabs(["✏️ Update Price", "➕ Add Service"])
    with edit_tab:
        if costs:
            options = {c["service_name"]: c for c in costs}
            c = options[st.selectbox("Service", list(options.keys()), key="admin_cost_service")]
            with st.form("edit_cost_form"):
                base = st.number_input("Base cost (₹)", min_value=0.0, step=50.0,
                                       value=float(c["base_cost"]))
                days = st.number_input("Estimated days", min_value=1, max_value=60,
                                       value=int(c["estimated_days"]))
                desc = st.text_input("Description", value=c["description"] or "")
                if st.form_submit_button("Update price", type="primary"):
                    ok, msg = update_repair_cost(c["cost_id"], base, days, desc)
                    show_result(ok, msg)
    with add_tab:
        with st.form("add_cost_form", clear_on_submit=True):
            name = st.text_input("Service name")
            base = st.number_input("Base cost (₹)", min_value=0.0, step=50.0)
            days = st.number_input("Estimated days", min_value=1, max_value=60, value=3)
            desc = st.text_input("Description")
            if st.form_submit_button("Add service", type="primary"):
                ok, msg = add_repair_cost(name, base, days, desc)
                (st.success if ok else st.error)(msg)


def page_warranties(user):
    page_header("Warranty Records", "Enter and update warranty information for every watch")
    rows = get_all_warranty_records()
    if not rows:
        st.info("No watches registered yet.")
        return
    df = pd.DataFrame(rows)[["watch_id", "customer_name", "brand", "model", "serial_number",
                             "purchase_date", "warranty_start_date", "warranty_expiry_date",
                             "warranty_status", "days_remaining"]]
    df.columns = ["Watch ID", "Customer", "Brand", "Model", "Serial No.", "Purchased",
                  "Warranty Start", "Warranty Expiry", "Status", "Days Left"]
    st.dataframe(df, hide_index=True, width="stretch")

    st.subheader("Add / update warranty")
    options = {f"#{r['watch_id']} – {r['brand']} {r['model']} ({r['serial_number']}) – "
               f"{r['customer_name']}": r for r in rows}
    w = options[st.selectbox("Select watch", list(options.keys()), key="admin_warranty_watch")]
    start_default = w["warranty_start_date"] or w["purchase_date"]
    expiry_default = w["warranty_expiry_date"] or start_default + timedelta(days=365 * 2)
    with st.form("warranty_form"):
        c1, c2 = st.columns(2)
        start = c1.date_input("Warranty start date", value=start_default)
        expiry = c2.date_input("Warranty expiry date", value=expiry_default)
        store = c1.text_input("Purchase store", value=w["purchase_store"] or "")
        invoice = c2.text_input("Invoice number", value=w["invoice_number"] or "")
        price = c1.number_input("Purchase price (₹)", min_value=0.0, step=100.0,
                                value=float(w["purchase_price"] or 0))
        notes = c2.text_input("Notes", value=w["notes"] or "")
        if st.form_submit_button("Save warranty", type="primary"):
            ok, msg = save_warranty(w["watch_id"], start, expiry, store, invoice, price, notes)
            show_result(ok, msg)
    if w["warranty_id"]:
        if st.button("Delete this warranty record"):
            ok, msg = delete_warranty(w["warranty_id"])
            show_result(ok, msg)


def page_reports(user):
    page_header("Reports", "Charts and downloadable data")
    requests = get_all_requests()
    if not requests:
        st.info("No data yet.")
        return
    df = pd.DataFrame(requests)

    left, right = st.columns(2)
    techs = get_all_technicians()
    if techs:
        tdf = pd.DataFrame(techs)[["full_name", "active_jobs", "max_active_jobs"]]
        tdf.columns = ["Technician", "Active Jobs", "Max Jobs"]
        workload_fig = px.bar(tdf, x="Technician", y=["Active Jobs", "Max Jobs"],
                              barmode="group", title="Technician Workload",
                              color_discrete_sequence=["#2f6690", "#d9a441"])
        workload_fig.update_layout(legend_title_text="", yaxis_title="Jobs")
        workload_fig.update_yaxes(dtick=1)
        left.plotly_chart(workload_fig, width="stretch")

    df["day"] = pd.to_datetime(df["created_at"]).dt.date
    daily = df.groupby("day").size().reset_index(name="Requests")
    daily_fig = px.bar(daily, x="day", y="Requests", title="New Requests per Day",
                       color_discrete_sequence=["#0f2a44"])
    daily_fig.update_layout(xaxis_title="Date")
    daily_fig.update_yaxes(dtick=1)
    right.plotly_chart(daily_fig, width="stretch")

    left, right = st.columns(2)
    done = df[df["status"].isin(["Completed", "Delivered"]) & df["final_cost"].notna()].copy()
    if not done.empty:
        done["final_cost"] = done["final_cost"].astype(float)
        revenue = done.groupby("recommended_service")["final_cost"].sum().reset_index()
        revenue.columns = ["Service", "Revenue (₹)"]
        left.plotly_chart(px.bar(revenue, x="Service", y="Revenue (₹)",
                                 title="Revenue by Service (completed repairs)",
                                 color_discrete_sequence=["#3a7ca5"]),
                          width="stretch")
    usage = fetch_all("""SELECT sp.part_name, SUM(rp.quantity_used) AS used
                         FROM repair_parts rp JOIN spare_parts sp ON sp.part_id = rp.part_id
                         GROUP BY sp.part_name ORDER BY used DESC""")
    if usage:
        udf = pd.DataFrame(usage)
        udf["used"] = udf["used"].astype(int)
        udf.columns = ["Part", "Units Used"]
        usage_fig = px.bar(udf, x="Part", y="Units Used", title="Spare Parts Usage",
                           color_discrete_sequence=["#c8553d"])
        usage_fig.update_yaxes(dtick=1)
        right.plotly_chart(usage_fig, width="stretch")

    st.subheader("Download data")
    export = requests_to_dataframe(requests, ["request_id", "customer_name", "brand", "model",
                                              "serial_number", "issue_type", "status",
                                              "technician_name", "estimated_cost",
                                              "final_cost", "warranty_covered",
                                              "expected_completion_date", "created_at",
                                              "completed_at"])
    st.download_button("⬇️ Download all service requests (CSV)",
                       export.to_csv(index=False).encode("utf-8"),
                       file_name="service_requests.csv", mime="text/csv")
