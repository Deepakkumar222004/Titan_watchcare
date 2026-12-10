"""
app.py  -  TITAN WATCHCARE (main file)
--------------------------------------
Start the application with:

    streamlit run app.py

How it works (simple version):
  1. On startup, the local SQLite database (watchcare.db) is automatically
     created and seeded with demo data if it does not exist yet.
  2. Streamlit runs this file from top to bottom every time the user
     clicks a button or changes a widget (this is called a "rerun").
  3. If nobody is logged in, the login / registration page is shown.
  4. If somebody is logged in, we look at their role and show the
     matching dashboard (customer, technician or admin).

Independent college project. Not an official Titan Company product.
"""

import streamlit as st

# set_page_config must be the FIRST Streamlit command in the app
from modules.utils import LOGO_ICON_PATH, LOGO_PATH

st.set_page_config(
    page_title="TITAN WATCHCARE",
    page_icon=LOGO_ICON_PATH,
    layout="wide",
)

from init_db import ensure_database_initialized                      # noqa: E402
from modules.admin_dashboard import show_admin_dashboard            # noqa: E402
from modules.auth import get_current_user, logout_user, show_login_page  # noqa: E402
from modules.customer_dashboard import show_customer_dashboard      # noqa: E402
from modules.db_connection import test_connection                   # noqa: E402
from modules.technician_dashboard import show_technician_dashboard  # noqa: E402
from modules.utils import DISCLAIMER, apply_page_style, show_flash_message  # noqa: E402

ROLE_LABELS = {"customer": "Customer", "technician": "Technician", "admin": "Administrator"}


def show_sidebar_header(user):
    """Logo, logged-in user details and the logout button in the sidebar."""
    logo_left, logo_mid, logo_right = st.sidebar.columns([1, 3, 1])
    logo_mid.image(LOGO_PATH, width="stretch")
    st.sidebar.markdown(f"**{user['full_name']}**  \n{ROLE_LABELS[user['role']]} · {user['email']}")
    if st.sidebar.button("🚪 Logout", width="stretch"):
        logout_user()
        st.rerun()
    st.sidebar.divider()


def main():
    apply_page_style()

    # Automatically create and seed watchcare.db if missing or incomplete
    try:
        ensure_database_initialized()
    except Exception as err:
        st.error("❌ Could not initialise the local SQLite database (`watchcare.db`).")
        st.code(str(err))
        st.info("Verify that the application has write permission in the project directory "
                "and that `database/schema.sql` and `database/seed_data.sql` exist.")
        st.stop()

    # Stop early with a clear message if SQLite is not reachable
    connected, message = test_connection()
    if not connected:
        st.error("❌ Cannot access the local SQLite database (`watchcare.db`).")
        st.code(message)
        st.info("Verify that `watchcare.db` is accessible and not locked or corrupted.")
        st.stop()

    user = get_current_user()
    if user is None:
        show_login_page()
        return

    show_sidebar_header(user)
    show_flash_message()   # success message from the previous action, if any

    # Role-based routing: each role gets its own dashboard
    if user["role"] == "customer":
        show_customer_dashboard()
    elif user["role"] == "technician":
        show_technician_dashboard()
    elif user["role"] == "admin":
        show_admin_dashboard()
    else:
        st.error("Unknown role. Please contact the administrator.")

    st.sidebar.caption(DISCLAIMER)


if __name__ == "__main__":
    main()
