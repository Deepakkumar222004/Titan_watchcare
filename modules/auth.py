"""
modules/auth.py
---------------
Login, registration, logout, password hashing and role-based access control.

Password hashing
    We never store the real password. We store a "hash": the result of
    running the password through PBKDF2-HMAC-SHA256 (a slow, one-way
    function from Python's built-in hashlib module) 100,000 times together
    with a random "salt". Stored format:

        pbkdf2_sha256$100000$<salt in hex>$<hash in hex>

    To check a login we hash the typed password again with the same salt
    and compare the two results.

Session
    After a successful login the user's details are saved in
    st.session_state["user"]. Streamlit keeps session_state between reruns
    for the same browser tab, so the user stays logged in until logout.
"""

import hashlib
import hmac
import os
import sqlite3

import streamlit as st

from modules.db_connection import fetch_one, transaction
from modules.utils import (APP_NAME, APP_TAGLINE, DISCLAIMER, LOGO_PATH, validate_email,
                           validate_password, validate_phone, validate_required)

HASH_ITERATIONS = 100_000


# ---------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------
def hash_password(password, salt_hex=None, iterations=HASH_ITERATIONS):
    """Turn a plain password into a salted PBKDF2 hash string."""
    if salt_hex is None:
        salt_hex = os.urandom(16).hex()          # new random salt for each user
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations
    )
    return f"pbkdf2_sha256${iterations}${salt_hex}${digest.hex()}"


def verify_password(password, stored_hash):
    """Return True if 'password' matches the stored hash string."""
    try:
        algorithm, iterations, salt_hex, _ = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        new_hash = hash_password(password, salt_hex, int(iterations))
        # compare_digest compares safely (takes the same time for any input)
        return hmac.compare_digest(new_hash, stored_hash)
    except (ValueError, AttributeError):
        return False


# ---------------------------------------------------------------------
# Database operations for accounts
# ---------------------------------------------------------------------
def get_user_by_email(email):
    """Fetch one user row by email (plus technician_id if the user is a technician)."""
    return fetch_one(
        """SELECT u.user_id, u.full_name, u.email, u.phone, u.password_hash,
                  u.role, u.is_active, t.technician_id
           FROM users u
           LEFT JOIN technicians t ON t.user_id = u.user_id
           WHERE u.email = ?""",
        (email.strip().lower(),),
    )


def authenticate(email, password):
    """Check login details.

    Returns (user_dict, "") on success or (None, "error message") on failure.
    """
    if not email or not password:
        return None, "Please enter both email and password."
    user = get_user_by_email(email)
    if user is None or not verify_password(password, user["password_hash"]):
        return None, "Invalid email or password."
    if not user["is_active"]:
        return None, "This account has been deactivated. Please contact the admin."
    user.pop("password_hash")   # never keep the hash in the session
    return user, ""


def register_customer(full_name, email, phone, password, confirm_password):
    """Create a new CUSTOMER account. Returns (True, msg) or (False, error)."""
    ok, msg = validate_required({"Full name": full_name, "Email": email,
                                 "Phone": phone, "Password": password})
    if not ok:
        return False, msg
    for check in (validate_email(email), validate_phone(phone),
                  validate_password(password)):
        if not check[0]:
            return check
    if password != confirm_password:
        return False, "Passwords do not match."

    try:
        with transaction() as cursor:
            cursor.execute(
                """INSERT INTO users (full_name, email, phone, password_hash, role)
                   VALUES (?, ?, ?, ?, 'customer')""",
                (full_name.strip(), email.strip().lower(), phone.strip(),
                 hash_password(password)),
            )
        return True, "Registration successful. You can now log in."
    except sqlite3.IntegrityError as err:
        if "UNIQUE constraint failed" in str(err):
            return False, "An account with this email already exists."
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


def create_technician_account(full_name, email, phone, password,
                              specialization, experience_years, max_active_jobs):
    """Admin only: create a user with role 'technician' AND its technicians row.

    Two INSERTs are needed, so they run inside one transaction:
    either both rows are saved, or neither is.
    """
    ok, msg = validate_required({"Full name": full_name, "Email": email,
                                 "Phone": phone, "Password": password,
                                 "Specialization": specialization})
    if not ok:
        return False, msg
    for check in (validate_email(email), validate_phone(phone),
                  validate_password(password)):
        if not check[0]:
            return check
    try:
        with transaction() as cursor:
            cursor.execute(
                """INSERT INTO users (full_name, email, phone, password_hash, role)
                   VALUES (?, ?, ?, ?, 'technician')""",
                (full_name.strip(), email.strip().lower(), phone.strip(),
                 hash_password(password)),
            )
            new_user_id = cursor.lastrowid
            cursor.execute(
                """INSERT INTO technicians
                       (user_id, specialization, experience_years, max_active_jobs)
                   VALUES (?, ?, ?, ?)""",
                (new_user_id, specialization.strip(), int(experience_years),
                 int(max_active_jobs)),
            )
        return True, f"Technician account created for {full_name}."
    except sqlite3.IntegrityError as err:
        if "UNIQUE constraint failed" in str(err):
            return False, "An account with this email already exists."
        return False, f"Database error: {err}"
    except sqlite3.Error as err:
        return False, f"Database error: {err}"


# ---------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------
def login_user(user):
    """Remember the logged-in user for this browser session."""
    st.session_state["user"] = user


def logout_user():
    """Forget the logged-in user and everything else in the session."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def get_current_user():
    """Return the logged-in user dict, or None if nobody is logged in."""
    return st.session_state.get("user")


def require_role(*allowed_roles):
    """Role-based access control.

    Call this at the top of every dashboard. If the user is not logged in,
    or their role is not in allowed_roles, an error is shown and Streamlit
    stops running the rest of the page (st.stop()).
    """
    user = get_current_user()
    if user is None:
        st.error("Please log in to continue.")
        st.stop()
    if user["role"] not in allowed_roles:
        st.error("Access denied: you do not have permission to view this page.")
        st.stop()
    return user


# ---------------------------------------------------------------------
# Login / registration page
# ---------------------------------------------------------------------
def show_login_page():
    """Draw the login and registration forms."""
    left, centre, right = st.columns([1, 2, 1])
    with centre:
        logo_left, logo_mid, logo_right = st.columns([1, 1, 1])
        logo_mid.image(LOGO_PATH, width="stretch")
        st.markdown(f"<h2 style='text-align:center; color:#13204a; margin-top:0;'>{APP_NAME}</h2>",
                    unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center; color:#555;'>{APP_TAGLINE}</p>",
                    unsafe_allow_html=True)

        login_tab, register_tab = st.tabs(["Login", "Customer Registration"])

        # ----- Login form -----
        with login_tab:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", type="primary",
                                                  width="stretch")
            if submitted:
                try:
                    user, error = authenticate(email, password)
                except sqlite3.Error as err:
                    user, error = None, f"Could not connect to the database: {err}"
                if user:
                    login_user(user)
                    st.success(f"Welcome, {user['full_name']}!")
                    st.rerun()
                else:
                    st.error(error)

            with st.expander("Demo accounts (sample data)"):
                st.markdown(
                    "| Role | Email | Password |\n|---|---|---|\n"
                    "| Admin | admin@watchcare.demo | Admin@123 |\n"
                    "| Technician | ravi.tech@watchcare.demo | Tech@123 |\n"
                    "| Customer | anita.customer@watchcare.demo | Customer@123 |"
                )
                st.caption("All demo accounts end with @watchcare.demo. "
                           "See the User Manual for the full list.")

        # ----- Registration form (customers only) -----
        with register_tab:
            with st.form("register_form", clear_on_submit=False):
                full_name = st.text_input("Full name")
                reg_email = st.text_input("Email address")
                phone = st.text_input("Mobile number (10 digits)")
                reg_password = st.text_input("Password", type="password",
                                             help="At least 8 characters with a letter and a number")
                confirm = st.text_input("Confirm password", type="password")
                register = st.form_submit_button("Create account", type="primary",
                                                 width="stretch")
            if register:
                ok, msg = register_customer(full_name, reg_email, phone,
                                            reg_password, confirm)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
            st.caption("Technician accounts are created by the admin.")

        st.caption(DISCLAIMER)
