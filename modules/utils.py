"""
modules/utils.py
----------------
Small helper functions used by many other modules:

* constants (issue types, repair status list, colours)
* input validation (email, phone, password, serial number)
* image upload validation and saving
* formatting helpers (currency, dates)
* small user-interface helpers (status badge, page style)
"""

import os
import re
import uuid
from datetime import date, datetime

import streamlit as st
from PIL import Image

# ---------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------
APP_NAME = "TITAN WATCHCARE"
APP_TAGLINE = "Intelligent Watch Service and Lifecycle Management Platform"
DISCLAIMER = ("Independent college project for learning purposes. "
              "Not an official Titan Company product and not connected "
              "to any Titan systems.")

# The issue types a customer can choose (must match the ENUM in schema.sql)
ISSUE_TYPES = [
    "Battery Problem",
    "Watch Not Working",
    "Broken Glass",
    "Strap Damage",
    "Time Accuracy Problem",
    "Water Damage",
    "Other",
]

# The repair workflow in order (must match the ENUM in schema.sql)
STATUS_FLOW = [
    "Request Submitted",
    "Assigned",
    "Under Repair",
    "Waiting for Parts",
    "Completed",
    "Delivered",
]

# Statuses that mean "work is still going on"
ACTIVE_STATUSES = ["Request Submitted", "Assigned", "Under Repair", "Waiting for Parts"]
FINISHED_STATUSES = ["Completed", "Delivered"]

STATUS_COLOURS = {
    "Request Submitted": "#6c757d",   # grey
    "Assigned": "#0d6efd",            # blue
    "Under Repair": "#fd7e14",        # orange
    "Waiting for Parts": "#d63384",   # pink
    "Completed": "#198754",           # green
    "Delivered": "#20603d",           # dark green
    "Normal": "#198754",
    "Potential Delay": "#e0a800",
    "Delayed": "#dc3545",
    "Active": "#198754",
    "Expired": "#dc3545",
    "Not Registered": "#6c757d",
    "In Stock": "#198754",
    "Low Stock": "#e0a800",
    "Out of Stock": "#dc3545",
}

# Image upload rules
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, "uploads")
ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png"]

# Project logo (full logo with name, and the watch symbol only for small places)
LOGO_PATH = os.path.join(PROJECT_ROOT, "assets", "logo.png")
LOGO_ICON_PATH = os.path.join(PROJECT_ROOT, "assets", "logo_icon.png")
MAX_IMAGE_SIZE_MB = 5


# ---------------------------------------------------------------------
# Validation helpers - each returns (True, "") or (False, "error message")
# ---------------------------------------------------------------------
def validate_email(email):
    """Check that an email looks like name@domain.ext"""
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$"
    if not email or not re.match(pattern, email.strip()):
        return False, "Please enter a valid email address."
    return True, ""


def validate_phone(phone):
    """Indian mobile number: exactly 10 digits, starting with 6, 7, 8 or 9."""
    if not phone or not re.match(r"^[6-9]\d{9}$", phone.strip()):
        return False, "Phone number must be 10 digits and start with 6, 7, 8 or 9."
    return True, ""


def validate_password(password):
    """Password must be at least 8 characters with a letter and a number."""
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must contain at least one letter and one number."
    return True, ""


def validate_serial_number(serial):
    """Serial number: 4-50 characters, only letters, numbers and hyphens."""
    if not serial or not re.match(r"^[A-Za-z0-9-]{4,50}$", serial.strip()):
        return False, ("Serial number must be 4-50 characters and contain only "
                       "letters, numbers and hyphens.")
    return True, ""


def validate_required(fields):
    """fields is a dict {"Label": value}. Returns an error for the first empty one."""
    for label, value in fields.items():
        if value is None or (isinstance(value, str) and not value.strip()):
            return False, f"{label} is required."
    return True, ""


# ---------------------------------------------------------------------
# Image upload helpers
# ---------------------------------------------------------------------
def validate_image_file(uploaded_file):
    """Check the extension, the size and that the file is a real image."""
    if uploaded_file is None:
        return True, ""  # image is optional
    extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return False, "Only JPG, JPEG and PNG images are allowed."
    size_mb = uploaded_file.size / (1024 * 1024)
    if size_mb > MAX_IMAGE_SIZE_MB:
        return False, f"Image is too large ({size_mb:.1f} MB). Maximum is {MAX_IMAGE_SIZE_MB} MB."
    try:
        image = Image.open(uploaded_file)
        image.verify()          # raises an error if the file is not a valid image
        uploaded_file.seek(0)   # go back to the start so we can save it later
    except Exception:
        return False, "The uploaded file is not a valid image."
    return True, ""


def save_uploaded_image(uploaded_file):
    """Save the image into the uploads folder with a unique name.

    Returns the RELATIVE path (for example "uploads/req_3f9a....png").
    This relative path is what gets stored in SQLite.
    """
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
    file_name = f"req_{uuid.uuid4().hex}.{extension}"   # unique, safe file name
    full_path = os.path.join(UPLOAD_FOLDER, file_name)
    with open(full_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return f"uploads/{file_name}"


def get_image_full_path(relative_path):
    """Convert the stored relative path into a full path on this computer."""
    if not relative_path:
        return None
    full_path = os.path.join(PROJECT_ROOT, relative_path)
    return full_path if os.path.exists(full_path) else None


# ---------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------
def format_currency(amount):
    """1200 -> '₹1,200.00'   None -> '-'"""
    if amount is None:
        return "-"
    return f"₹{float(amount):,.2f}"


def format_date(value):
    """date/datetime -> '09 Dec 2026'   None -> '-'"""
    if value is None:
        return "-"
    if isinstance(value, (datetime, date)):
        return value.strftime("%d %b %Y")
    return str(value)


def format_datetime(value):
    """datetime -> '09 Dec 2026, 03:45 PM'"""
    if value is None:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %I:%M %p")
    return format_date(value)


# ---------------------------------------------------------------------
# Small user-interface helpers
# ---------------------------------------------------------------------
def status_badge(text):
    """Return HTML for a small coloured label, e.g. a status or stock badge."""
    colour = STATUS_COLOURS.get(text, "#6c757d")
    return (f"<span style='background-color:{colour}; color:white; "
            f"padding:3px 10px; border-radius:12px; font-size:0.85rem; "
            f"font-weight:600;'>{text}</span>")


def show_badge(label, text):
    """Show 'Label: [badge]' on the page."""
    st.markdown(f"**{label}:** {status_badge(text)}", unsafe_allow_html=True)


def apply_page_style():
    """A very small amount of CSS for a clean, consistent look.

    The main colours (blue / navy, taken from the logo) are set in
    .streamlit/config.toml.
    """
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2rem;}
        [data-testid="stSidebar"] {border-right: 1px solid #dfe6f0;}
        [data-testid="stMetric"] {
            background-color: #f6f8fb;
            border: 1px solid #e1e6ee;
            border-radius: 10px;
            padding: 12px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def show_result(ok, message, refresh=True):
    """Show the result of an action (green success or red error).

    When refresh=True and the action worked, the page is re-run so every
    table shows the new data from SQLite. A normal st.success() message
    would disappear during that re-run, so we keep it in session_state
    and show it again at the top of the next run (see show_flash_message).
    """
    if ok and refresh:
        st.session_state["flash_message"] = message
        st.rerun()
    if ok:
        st.success(message)
    else:
        st.error(message)


def show_flash_message():
    """Show (once) a success message saved by show_result() before a re-run."""
    message = st.session_state.pop("flash_message", None)
    if message:
        st.success(f"✅ {message}")


def page_header(title, subtitle=""):
    """Consistent title area for every page."""
    st.title(title)
    if subtitle:
        st.caption(subtitle)
