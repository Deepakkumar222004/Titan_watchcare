# The Big Picture

TITAN WATCHCARE has **no separate backend server** such as Flask or Django. Streamlit runs the
Python code on the server and sends the finished page to the browser. The Python functions
in the `modules` folder are the "backend": they validate input, apply the business rules and
talk to MySQL.

```mermaid
%% caption: Figure 1 – Three layers of the application
flowchart TB
    B["🌐 Web browser<br/>(customer / technician / admin)"]
    subgraph S["Python process started by: streamlit run app.py"]
        direction TB
        A["app.py<br/>login check + role routing"]
        D["Dashboards<br/>customer_dashboard.py<br/>technician_dashboard.py<br/>admin_dashboard.py"]
        L["Business logic<br/>auth · diagnosis · repair_tracking<br/>warranty · cost_estimation<br/>spare_parts · delay_detection · utils"]
        C["db_connection.py<br/>fetch_all · fetch_one · execute · transaction"]
        A --> D --> L --> C
    end
    M[("MySQL<br/>titan_watchcare<br/>9 tables")]
    U[["uploads/ folder<br/>watch photos"]]
    B <-- "clicks & form values /<br/>updated page" --> A
    C <-- "SQL with %s parameters /<br/>rows" --> M
    L -- "save image file" --> U
```

| Layer | Files | Job |
|---|---|---|
| Presentation (UI) | `app.py`, `*_dashboard.py` | Draw pages, forms, tables and charts with Streamlit |
| Business logic | `auth.py`, `diagnosis.py`, `repair_tracking.py`, `warranty.py`, `cost_estimation.py`, `spare_parts.py`, `delay_detection.py`, `utils.py` | Rules, validation, calculations |
| Data access | `db_connection.py` | The only file that opens MySQL connections |
| Storage | MySQL + `uploads/` folder | Permanent data and photo files |

# How Streamlit Communicates with Python Functions

## The rerun model

A Streamlit app is a normal Python script. **Every time the user interacts** – clicks a
button, picks from a dropdown, ticks a box – Streamlit runs `app.py` again **from top to
bottom**. This is called a *rerun*. Each widget call returns the widget's current value:

```python
issue_type = st.selectbox("What is the problem?", ISSUE_TYPES)   # returns e.g. "Broken Glass"
show_diagnosis_card(get_preliminary_diagnosis(issue_type, watch_id))
```

When the customer picks a different issue, the script reruns, `issue_type` has the new value,
`get_preliminary_diagnosis()` is called again, and the diagnosis box shows the new result. No
JavaScript is needed: the Python function call *is* the communication.

## What happens in one run of app.py

```python
def main():
    apply_page_style()
    connected, message = test_connection()          # 1. can we reach MySQL?
    if not connected:
        ...                                         #    show help and st.stop()
    user = get_current_user()                       # 2. who is logged in?
    if user is None:
        show_login_page()                           # 3a. nobody -> login page
        return
    show_sidebar_header(user)                       # 3b. logo, name, Logout button
    show_flash_message()                            #     message from the last action
    if user["role"] == "customer":                  # 4. role-based routing
        show_customer_dashboard()
    elif user["role"] == "technician":
        show_technician_dashboard()
    elif user["role"] == "admin":
        show_admin_dashboard()
```

Each dashboard function draws a radio list in the sidebar (`st.sidebar.radio("Navigation", ...)`)
and calls the function for the chosen page, for example `page_track_repair(user)`.

## Remembering things between reruns: session_state

Normal Python variables are lost when the script reruns. `st.session_state` is a dictionary
that Streamlit keeps **for each browser tab** between reruns. The app uses it for:

| Key | Set by | Used for |
|---|---|---|
| `st.session_state["user"]` | `login_user()` in `auth.py` | Who is logged in (id, name, email, role, technician_id) |
| `st.session_state["flash_message"]` | `show_result()` in `utils.py` | A success message that must survive one rerun |
| widget keys such as `"technician_request"` | Streamlit | The selected item in a dropdown |

`logout_user()` simply deletes everything in `st.session_state`, so the next rerun shows the
login page.

# How Form Submissions Work

Widgets inside `st.form(...)` do **not** cause a rerun when they change. Everything is sent
together when the user clicks the form's submit button. This is used for every data-entry
screen. Example from `page_my_watches()` in `modules/customer_dashboard.py`:

```python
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
```

Step by step:

1. The customer types the values and clicks **Save watch**.
2. Streamlit reruns the script. This time `st.form_submit_button(...)` returns `True` and the
   four variables contain what was typed.
3. `add_watch()` validates the values (required fields, serial-number format, date not in the
   future) and runs the `INSERT`.
4. It returns a pair `(ok, message)`. Every action function in the project follows this
   pattern, so the page just shows a green or red message.
5. Because the watch table is drawn *after* the form in the same run, the new watch appears
   immediately.

**show_result() and the flash message.** For actions where the page should be re-drawn with
fresh data (assigning a technician, updating a status, saving notes…), the dashboards call
`show_result(ok, msg)` from `modules/utils.py`:

```python
def show_result(ok, message, refresh=True):
    if ok and refresh:
        st.session_state["flash_message"] = message   # keep the message
        st.rerun()                                    # run the page again with new data
    if ok:
        st.success(message)
    else:
        st.error(message)
```

`st.rerun()` stops the current run and starts a new one, so a normal `st.success()` would
vanish. The message is stored in `session_state` and `show_flash_message()` displays it once at
the top of the next run.

# How Python Connects to MySQL

All database access goes through `modules/db_connection.py`.

## Reading the credentials

```python
from dotenv import load_dotenv
load_dotenv()                      # reads .env and puts the values into os.environ

def get_db_config(include_database=True):
    config = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "autocommit": False,
    }
    if include_database:
        config["database"] = os.getenv("DB_NAME", "titan_watchcare")
    return config
```

The password is only in `.env`, never in the code. `autocommit=False` means nothing is saved
until the code calls `commit()`.

## Opening a connection

```python
def get_connection(include_database=True):
    return mysql.connector.connect(**get_db_config(include_database))
```

A new connection is opened for each operation and **always closed** in a `finally:` block, so
connections are never leaked even when an error happens.

# How Database Queries Execute

## The four helper functions

| Function | Use it for | Returns |
|---|---|---|
| `fetch_all(query, params)` | SELECT many rows | list of dictionaries, e.g. `[{"watch_id": 1, "brand": "Titan", …}]` |
| `fetch_one(query, params)` | SELECT one row | one dictionary, or `None` |
| `execute(query, params)` | one INSERT / UPDATE / DELETE | `{"last_id": new id, "rows": rows changed}` |
| `transaction()` | several related changes | a cursor inside a `with` block |

```python
def fetch_all(query, params=None):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)   # rows come back as dicts
        cursor.execute(query, params or ())     # MySQL runs the query
        rows = cursor.fetchall()
        cursor.close()
        return rows
    finally:
        conn.close()

def execute(query, params=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()                           # make the change permanent
        result = {"last_id": cursor.lastrowid, "rows": cursor.rowcount}
        cursor.close()
        return result
    except MySQLError:
        conn.rollback()                         # undo on error
        raise
    finally:
        conn.close()
```

## Parameterized queries (protection against SQL injection)

Values are **never** joined into the SQL text. The SQL contains `%s` placeholders and the
values are passed separately:

```python
# SAFE - what the project does
fetch_all("SELECT * FROM watches WHERE customer_id = %s", (customer_id,))

# UNSAFE - never done in this project
fetch_all(f"SELECT * FROM users WHERE email = '{email}'")
```

With the unsafe version, someone could type `' OR '1'='1` as their email and change the
meaning of the query. With `%s`, MySQL treats the input purely as data, so it can never become
part of the SQL command.

## Transactions

Some actions change more than one table. If only half of the changes were saved, the data
would be wrong (for example, stock reduced but the part not recorded). `transaction()` makes
them all-or-nothing:

```python
@contextmanager
def transaction():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        yield cursor          # the code inside the "with" block runs here
        conn.commit()         # all statements succeeded -> save everything
    except Exception:
        conn.rollback()       # any error -> undo everything
        raise
    finally:
        cursor.close()
        conn.close()
```

Transactions are used in: customer and technician account creation, creating a service
request, assigning a technician, every status change, saving notes, saving a warranty,
recording/removing spare parts and adjusting stock.

`SELECT ... FOR UPDATE` inside a transaction **locks** the row until commit. It is used before
changing stock or status, so two people clicking at the same moment cannot both use the last
spare part.

# How Records Are Inserted, Updated, Deleted and Retrieved

Real examples from the code:

| Operation | Function (file) | SQL |
|---|---|---|
| **Insert** | `add_watch()` (customer_dashboard.py) | `INSERT INTO watches (customer_id, brand, model, serial_number, purchase_date) VALUES (%s, %s, %s, %s, %s)` |
| **Retrieve** | `get_customer_watches()` (customer_dashboard.py) | `SELECT watch_id, brand, model, serial_number, purchase_date, created_at FROM watches WHERE customer_id = %s ORDER BY watch_id` |
| **Update** | `update_watch()` (customer_dashboard.py) | `UPDATE watches SET brand = %s, model = %s, purchase_date = %s WHERE watch_id = %s AND customer_id = %s` |
| **Delete** | `delete_watch()` (customer_dashboard.py) | `DELETE FROM watches WHERE watch_id = %s AND customer_id = %s` |
| **Update** | `update_repair_cost()` (cost_estimation.py) | `UPDATE repair_costs SET base_cost = %s, estimated_days = %s, description = %s WHERE cost_id = %s` |
| **Delete** | `delete_part()` (spare_parts.py) | `DELETE FROM spare_parts WHERE part_id = %s` |

Database errors are turned into friendly messages using MySQL error numbers:

```python
except MySQLError as err:
    if err.errno == errorcode.ER_DUP_ENTRY:          # 1062: UNIQUE value already exists
        return False, "This serial number is already registered."
```

`delete_part()` similarly catches error 1451 (`ER_ROW_IS_REFERENCED_2`) and explains that a
part already used in repairs cannot be deleted.

# How Authentication Works

## Registration

`register_customer()` in `modules/auth.py`:

1. checks that all fields are filled (`validate_required`), the email format
   (`validate_email`), the phone (`validate_phone`: 10 digits starting 6–9) and the password
   rules (`validate_password`: 8+ characters, a letter and a number);
2. checks both password boxes match;
3. hashes the password and inserts the user with role `customer`;
4. if MySQL reports a duplicate email (error 1062) it returns *"An account with this email
   already exists."*

## Password hashing

```python
def hash_password(password, salt_hex=None, iterations=HASH_ITERATIONS):
    if salt_hex is None:
        salt_hex = os.urandom(16).hex()          # new random salt for each user
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations
    )
    return f"pbkdf2_sha256${iterations}${salt_hex}${digest.hex()}"
```

* **PBKDF2-HMAC-SHA256** from Python's built-in `hashlib` – no extra package needed.
* **100,000 iterations** make guessing passwords very slow for an attacker.
* A **random salt** per user means two people with the same password get different hashes.
* A hash is **one-way**: the real password cannot be calculated back from it.

`verify_password()` splits the stored string, hashes the typed password again with the same
salt and iterations, and compares the results using `hmac.compare_digest()` (which takes the
same time whether the strings match or not).

## Login

`authenticate(email, password)` loads the user by email (with `LEFT JOIN technicians` to get
the `technician_id`), verifies the password, rejects deactivated accounts, **removes the hash**
from the dictionary and returns it. `login_user()` saves it in `st.session_state["user"]`.

## Role-based access control (three layers)

1. **Routing** – `app.py` only calls the dashboard that matches `user["role"]`, so other roles'
   pages are never even drawn.
2. **Page guard** – every dashboard starts with `require_role("customer")`,
   `require_role("technician")` or `require_role("admin")`. If the role does not match, it shows
   *Access denied* and calls `st.stop()`.
3. **Data filters in SQL** – even inside a dashboard, queries are limited to the user's own
   data:

| Rule | How it is enforced |
|---|---|
| Customers see only their own watches/requests/warranties | `WHERE w.customer_id = %s` with the logged-in user's id (`get_customer_watches`, `get_customer_requests`, `get_customer_request`, `get_customer_warranties`) |
| Customers can only raise requests for their own watch | `create_service_request()` checks `watch_id` **and** `customer_id` first |
| Technicians see only assigned requests | `WHERE sr.technician_id = %s` (`get_technician_requests`, `get_technician_request`) |
| Technicians can only update their own requests | `update_status()`, `save_technician_notes()`, `record_part_usage()` and `remove_part_usage()` all compare the request's `technician_id` with the user's |
| Only admins create technicians | `create_technician_account()` is only called from the admin's Technicians page |

# How the Diagnosis Logic Works

`modules/diagnosis.py` contains a dictionary `DIAGNOSIS_RULES`. The key is the issue type; the
value holds the possible problem, explanation, recommended service and whether the issue is a
warranty-covered fault.

| Issue type | Possible problem | Recommended service | Warranty-covered type? |
|---|---|---|---|
| Battery Problem | Weak or dead battery | Battery Replacement | No |
| Watch Not Working | Movement fault or completely drained battery | Movement Repair | Yes |
| Broken Glass | Cracked or shattered watch glass (crystal) | Glass Replacement | No |
| Strap Damage | Torn, worn or broken strap / bracelet | Strap Replacement | No |
| Time Accuracy Problem | Movement needs regulation or servicing | Movement Repair | Yes |
| Water Damage | Moisture inside the watch case | Water Damage Service | No |
| Other | Needs physical inspection | General Inspection | No |

`get_preliminary_diagnosis(issue_type, watch_id)`:

1. looks up the rule (`get_rule`);
2. reads the service's price and days from `repair_costs` (`get_service_cost`);
3. reads the watch's warranty and works out its status (`get_warranty_for_watch`,
   `get_warranty_status`);
4. calls `build_diagnosis()`, which decides
   `warranty_covered = (warranty status is "Active") and (rule says covered)`, and
   `payable_amount = 0 if warranty_covered else base_cost`
   (`calculate_payable_amount()` in `cost_estimation.py`).

This is **rule-based**, not machine learning. The uploaded photo is saved for the technician
but **not analysed** by the program; the app says this clearly on screen.

## Image upload

`validate_image_file()` (utils.py) checks the extension (jpg/jpeg/png), the size (≤ 5 MB) and
that Pillow can actually open the file as an image. `save_uploaded_image()` saves it in
`uploads/` with a random unique name (`req_<uuid>.png`) and returns the **relative path**,
which is stored in `service_requests.image_path`. If saving the request then fails, the image
file is deleted again.

# How Repair Tracking Works

## Allowed status changes

```python
ALLOWED_TRANSITIONS = {
    "Request Submitted": ["Assigned"],
    "Assigned": ["Under Repair", "Waiting for Parts"],
    "Under Repair": ["Waiting for Parts", "Completed"],
    "Waiting for Parts": ["Under Repair"],
    "Completed": ["Delivered"],
    "Delivered": [],
}
```

```mermaid
%% caption: Figure 2 – Repair status workflow (who normally makes each change)
stateDiagram-v2
    direction TB
    [*] --> RequestSubmitted : customer submits
    RequestSubmitted --> Assigned : admin assigns technician
    Assigned --> UnderRepair : technician
    Assigned --> WaitingForParts : technician
    UnderRepair --> WaitingForParts : part not in stock
    WaitingForParts --> UnderRepair : part arrived
    UnderRepair --> Completed : technician (needs completion notes)
    Completed --> Delivered : admin hands over
    Delivered --> [*]
    RequestSubmitted : Request Submitted
    UnderRepair : Under Repair
    WaitingForParts : Waiting for Parts
```

The dropdowns only offer `get_next_statuses(current_status)`, and `update_status()` checks
`is_valid_transition()` again on the server, so an impossible jump (e.g. Request Submitted →
Delivered) is refused even if someone tried to bypass the page.

## update_status() step by step

1. Only technicians and admins may call it.
2. Inside a transaction, the request row is locked with `SELECT ... FOR UPDATE`.
3. A technician must be the one assigned to the request.
4. The transition must be allowed.
5. "Completed" needs completion notes; it also sets `completed_at = NOW()`.
6. `UPDATE service_requests SET status = ...`
7. `INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by) ...`
8. Commit – both changes are saved together.

`assign_technician()` works the same way: it updates `technician_id`, the expected completion
date and the status (to *Assigned*), and inserts a history row such as *"Assigned to Priya
Sharma"*.

## Showing the timeline

`get_status_history()` reads `repair_updates` joined with `users` (to show who made each
change). `show_progress_tracker()` draws the six steps; *Waiting for Parts* is only ticked if
it really appears in the history. `show_status_history()` lists each change with its time,
person and note.

# Other Modules

## Spare parts – record_part_usage()

One transaction does all of this:

1. check the request is assigned to this technician and is not finished;
2. `SELECT quantity_available ... FOR UPDATE` to lock the part row;
3. if `quantity_available < quantity` → return *"Not enough stock…"* (nothing is changed);
4. `UPDATE spare_parts SET quantity_available = quantity_available - %s`;
5. add a `repair_parts` row, or increase `quantity_used` if the part was already recorded.

The `CHECK (quantity_available >= 0)` constraint in MySQL is a second safety net.
`adjust_stock()` (admin) also refuses any change that would make stock negative.

## Warranty – modules/warranty.py

`get_warranty_status()` compares the expiry date with `date.today()`. `save_warranty()` checks
the dates (`validate_warranty_dates`), then updates the record if the watch already has one,
otherwise inserts a new one.

## Cost estimation – modules/cost_estimation.py

Reads and updates the `repair_costs` price list and saves `final_cost`. The admin's *Final Cost*
tab suggests *service cost + parts total* (₹0 if covered by warranty).

## Delay detection – modules/delay_detection.py

`assess_delay()` checks simple rules in order; the first match wins:

| # | Condition | Result |
|---|---|---|
| 1 | Status is Completed or Delivered | Normal |
| 2 | Today is after `expected_completion_date` | **Delayed** |
| 3 | Status is Waiting for Parts (spare parts not available) | Potential Delay |
| 4 | Still Request Submitted for 2 or more days | Potential Delay |
| 5 | Technician's active jobs ≥ their `max_active_jobs` | Potential Delay |
| 6 | Due within 1 day but still Submitted/Assigned | Potential Delay |
| 7 | Otherwise | Normal |

`get_technician_workloads()` counts each technician's unfinished requests with one
`GROUP BY` query, and `add_delay_info()` adds `delay_level` and `delay_reason` to every request
before it is displayed.

# How Each Module Communicates with the Database

| Module | Reads tables | Writes tables |
|---|---|---|
| `auth.py` | users, technicians | users, technicians |
| `customer_dashboard.py` | watches, service_requests | watches |
| `diagnosis.py` | repair_costs, warranties (through other modules) | – |
| `repair_tracking.py` | service_requests, watches, users, technicians, repair_updates | service_requests, repair_updates |
| `warranty.py` | warranties, watches, users | warranties |
| `cost_estimation.py` | repair_costs | repair_costs, service_requests (final_cost) |
| `spare_parts.py` | spare_parts, repair_parts, service_requests | spare_parts, repair_parts |
| `delay_detection.py` | technicians, service_requests | – |
| `admin_dashboard.py` | all tables (statistics, reports) | users, technicians |
| `technician_dashboard.py` | through repair_tracking and spare_parts | through repair_tracking and spare_parts |
| `init_db.py` | – | creates the database, all tables, demo data |

# Real-Time Data Flow

This chapter follows one repair request through the whole system. It is exactly what happened
when the documentation screenshots were taken (request **#9**).

```mermaid
%% caption: Figure 3 – Data flow for one repair request
sequenceDiagram
    autonumber
    actor C as Customer
    participant UI as Streamlit page
    participant PY as Python modules
    participant DB as MySQL
    actor A as Admin
    actor T as Technician
    C->>UI: Choose watch + "Broken Glass", add photo, Submit
    UI->>PY: create_service_request(...)
    PY->>PY: validate image, check watch owner, build diagnosis
    PY->>DB: INSERT service_requests + INSERT repair_updates (one transaction)
    DB-->>PY: request_id = 9
    PY-->>UI: "Repair request #9 submitted"
    A->>UI: Open Service Requests
    UI->>PY: get_all_requests()
    PY->>DB: SELECT ... JOIN watches, users, technicians
    DB-->>UI: rows including #9 (Request Submitted)
    A->>UI: Assign Priya Sharma
    UI->>PY: assign_technician(9, 2, date, admin)
    PY->>DB: UPDATE service_requests + INSERT repair_updates
    T->>UI: Open Assigned Requests
    UI->>PY: get_technician_requests(2)
    PY->>DB: SELECT ... WHERE technician_id = 2
    T->>UI: Update status to "Under Repair"
    UI->>PY: update_status(9, "Under Repair", technician)
    PY->>DB: SELECT FOR UPDATE, UPDATE status, INSERT repair_updates, COMMIT
    C->>UI: Click "Refresh status"
    UI->>PY: get_customer_request(9, customer) + get_status_history(9)
    PY->>DB: SELECT ...
    DB-->>UI: status = Under Repair, full history
```

## Step 1 – Customer submits a service request

The customer selects the watch and *Broken Glass*, types a description, attaches a photo and
clicks **Submit repair request** (`page_new_request()` in `customer_dashboard.py`).

## Step 2 – Python validates the data

* `validate_image_file()` – JPG/PNG, ≤ 5 MB, really an image.
* `save_uploaded_image()` – saves `uploads/req_<random>.png`.
* `create_service_request()` – checks that the watch belongs to this customer, then
  `get_preliminary_diagnosis()` produces: *Cracked or shattered watch glass (crystal)* →
  *Glass Replacement*, ₹1,200, 3 days, not covered by warranty.

## Step 3 – MySQL stores the record

In one transaction:

```sql
INSERT INTO service_requests (watch_id, issue_type, issue_description, image_path,
    possible_problem, recommended_service, estimated_cost, warranty_covered, status,
    expected_completion_date)
VALUES (9, 'Broken Glass', 'Glass cracked after the watch fell on the floor.',
    'uploads/req_92af….png', 'Cracked or shattered watch glass (crystal)',
    'Glass Replacement', 1200.00, FALSE, 'Request Submitted', '2026-12-12');

INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by)
VALUES (9, NULL, 'Request Submitted', 'Request created by customer', 10);
```

MySQL gives the new row `request_id = 9`, which the customer sees in the success message.

## Step 4 – Admin retrieves the request

When the admin opens **Service Requests**, `get_all_requests()` runs the five-table `SELECT`
again, so request #9 appears – there is no copy or cache. The admin also sees it counted under
*Unassigned* on the dashboard. The admin chooses Priya Sharma and clicks **Assign technician**;
`assign_technician()` updates the row and adds the history row *"Assigned to Priya Sharma"*.

## Step 5 – Technician updates the status

Priya logs in. `get_technician_requests(2)` returns only requests with `technician_id = 2`,
including #9 with the customer's photo. She sets the status to *Under Repair* with the note
*"Inspection started"*, saves diagnosis and completion notes, records spare part SP-003, and
later marks the repair *Completed* with the note *"Ready for pickup"*.

## Step 6 – MySQL stores each update

Each status change runs `update_status()`: lock the row, check permission and transition,
`UPDATE service_requests`, `INSERT INTO repair_updates`, `COMMIT`. Recording SP-003 reduced its
stock from 2 to 1 and inserted a `repair_parts` row in the same transaction. Finally the admin
saved a final cost of ₹2,100 and changed the status to *Delivered*.

## Step 7 – Customer refreshes and sees the latest status

The customer clicks **Refresh status** on **Track Repair**. The page reruns,
`get_customer_request(9, customer_id)` and `get_status_history(9)` read the current rows from
MySQL, and the tracker shows **Delivered** with all five history entries (see the *Tracking a
delivered request* figure in the User Manual).

## Is it "real-time"?

* **Yes, the data is live:** every page reads straight from MySQL each time it runs, and every
  change is committed to MySQL immediately. Any user who opens or refreshes a page sees the
  latest committed data.
* **No push notifications:** Streamlit pages do not update by themselves when *another* user
  changes something. The user sees the change on the next rerun – when they click
  **Refresh**, switch pages or interact with the page. This is described as **database-backed
  updates with refresh-based visibility**.

# Common Errors and How to Fix Them

| Error message | Meaning | Fix |
|---|---|---|
| `mysql.connector.errors.ProgrammingError: 1045 (28000): Access denied` | Wrong DB_USER or DB_PASSWORD | Correct `.env` |
| `1049 (42000): Unknown database` | Database not created | `python init_db.py` |
| `2003 (HY000): Can't connect to MySQL server` | MySQL not running / wrong port | Start MySQL, check `DB_PORT` |
| `1146 (42S02): Table 'titan_watchcare.xxx' doesn't exist` | Tables not created | `python init_db.py` |
| `1062: Duplicate entry` | A UNIQUE value already exists (email, serial number, part code, service name) | The app shows a friendly message; choose another value |
| `1451: Cannot delete or update a parent row` | Trying to delete a row other rows still use | Expected protection (e.g. spare part used in repairs) |
| `3819: Check constraint ... is violated` | A value broke a CHECK rule (e.g. negative stock) | Fix the input; the Python code normally prevents this |
| `ModuleNotFoundError: No module named 'mysql'` | Package not installed | `pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'modules'` | Run from wrong folder | Run commands from the folder containing `app.py` |
| `StreamlitAPIException: set_page_config() can only be called once` | Extra `st.set_page_config` added in a module | Keep it only at the top of `app.py` |
| `DuplicateWidgetID` | Two widgets with the same label and no key on one page | Give one of them a unique `key=` |
| Page selection jumps to another item after saving | A dropdown label changed between reruns | Keep labels stable (the project leaves status/quantity out of dropdown labels) and use `key=` |
