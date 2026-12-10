# Abstract

Watch owners often find it difficult to keep track of servicing, repairs, warranty validity,
repair charges and spare-part availability, while service centres struggle to manage incoming
repair requests, technician assignments, inventory and delays. Most of this work is still done
with paper job cards, phone calls and spreadsheets.

**TITAN WATCHCARE – Intelligent Watch Service and Lifecycle Management Platform** is a
web application that brings customers, technicians and administrators onto one system. It is
built only with **Python**, **Streamlit** and **MySQL**. Customers register their watches,
raise repair requests with a photo, receive an instant rule-based preliminary diagnosis and
cost estimate, check warranty eligibility and track their repair through a six-stage
timeline. Technicians view their assigned jobs, record diagnosis notes, update status and
record spare parts, with stock updated automatically. Administrators assign work, manage
prices, inventory, warranties and accounts, and use a rule-based delay detector and charts to
monitor the service centre.

All data is stored in a normalised MySQL database of nine tables with primary keys, foreign
keys and constraints. Passwords are hashed with PBKDF2-SHA256, all SQL is parameterized,
multi-step changes use transactions, and role-based access control is enforced at the page
and the query level. The system was verified with 49 automated tests and an end-to-end browser
test that carried a request from submission to delivery.

**Keywords:** watch service management, repair tracking, rule-based diagnosis, warranty
management, inventory, Streamlit, MySQL, Python.

# Introduction

A wristwatch is a long-term possession: batteries need replacing every few years, glasses
crack, straps wear out, and movements need servicing. Each of these events produces
information – what went wrong, who repaired it, which parts were used, how much it cost and
whether the warranty applied. When this information is scattered across paper slips and
memory, customers do not know the status of their watch and service centres cannot see where
work is getting stuck.

TITAN WATCHCARE treats the whole service **lifecycle** of a watch as data: registration,
warranty, each repair request, every status change, every spare part used and every final
cost are recorded in one database and shown to the right person through a simple web
interface.

The project is an **independent student project** created for learning purposes. It is not an
official Titan Company product and does not connect to any Titan system. "TITANS" is the
project team's own logo.

## Scope

* A single service centre with one administrator, several technicians and many customers.
* Quartz and general wrist-watch repairs covered by seven issue categories.
* Runs locally (or on any server) with Python, Streamlit and MySQL – no paid services, no
  external APIs.

# Problem Statement

**For watch owners**

* No single place to keep watch details, purchase dates and warranty information.
* No visibility into repair progress – customers have to call or visit the centre.
* No idea of the likely repair cost before handing over the watch.
* Unclear whether a problem is covered by warranty.

**For service centres**

* Repair requests recorded on paper or in spreadsheets are easy to lose.
* Assigning work fairly is difficult without seeing each technician's workload.
* Spare-part stock is not linked to repairs, so parts run out unexpectedly.
* Delays are noticed only after customers complain.
* No reliable history for reports or decision-making.

**Problem to solve:** build a simple, reliable, centralised system that records the complete
service lifecycle of a watch and gives each user – customer, technician and administrator –
exactly the information and actions they need.

# Objectives

1. Provide secure registration and login with three roles and role-based access control.
2. Let customers register watches and raise repair requests with an optional photo.
3. Give an instant, clearly labelled **preliminary rule-based diagnosis** and **cost estimate**.
4. Maintain **digital warranty records** and decide eligibility with date-based logic.
5. Track every repair through a defined **status workflow** with a complete, time-stamped
   history.
6. Manage **spare parts inventory**, link parts to repairs, update stock automatically and
   prevent negative stock.
7. Warn about **potential delays** using simple, explainable rules.
8. Give administrators dashboards, management screens and reports based on live data.
9. Keep the code modular, commented and easy for students to understand and extend.

# Existing System

In a typical small service centre today:

| Activity | How it is usually done | Problems |
|---|---|---|
| Recording a repair | Paper job card or register | Lost cards, unreadable handwriting, no search |
| Informing the customer | Phone calls | Time-consuming; customer must call to ask |
| Assigning technicians | Verbal, by the manager | Uneven workload, no record |
| Estimating cost | Manager's experience | Inconsistent prices |
| Warranty check | Customer brings the paper card | Card lost → warranty cannot be proven |
| Spare parts | Separate stock book or spreadsheet | Not linked to repairs; stock-outs discovered late |
| Reports | Manual counting | Slow and error-prone |

# Proposed System

TITAN WATCHCARE replaces these manual steps with one database-backed web application.

| Feature | How the proposed system handles it |
|---|---|
| AI-based watch diagnosis | Rule-based engine maps the selected issue to a possible problem, explanation, recommended service and cost. Clearly labelled as preliminary; no false claim of image recognition. |
| Smart repair tracking | Six-stage workflow with allowed transitions; every change stored in `repair_updates` with time and user; visual tracker and timeline. |
| Digital warranty management | Admin enters warranty records; status (Active / Expired / Not Registered) calculated from dates; eligibility shown to the customer and used in cost estimation. |
| Repair cost estimation | Admin-managed price list; estimate shown immediately; ₹0 payable when an active warranty covers the fault; final cost recorded by admin. |
| Smart spare parts management | Inventory with compatibility, minimum levels and calculated stock status; parts recorded per repair in a transaction; low-stock alerts; stock never negative. |
| Predictive repair delay detection | Six ordered rules using status, expected date, technician workload and parts availability → Normal / Potential Delay / Delayed with a reason. |
| Centralised service management | Admin dashboard, request management, customer/technician management, reports and CSV export. |

**Advantages:** one source of truth, transparency for customers, fair workload distribution,
fewer stock-outs, early warning of delays, consistent pricing, permanent history, secure
access.

# System Architecture

```mermaid
%% caption: Figure 1 – System architecture
flowchart LR
    subgraph Users["Users (web browser)"]
        CU["Customer"]
        TE["Technician"]
        AD["Admin"]
    end
    subgraph App["Streamlit application (Python)"]
        MAIN["app.py<br/>page config · DB check · login check · role routing"]
        subgraph UI["Presentation layer"]
            direction TB
            CD["customer_dashboard.py"]
            TD["technician_dashboard.py"]
            ADD["admin_dashboard.py"]
        end
        subgraph BL["Business logic layer"]
            direction TB
            AU["auth.py"]
            DI["diagnosis.py"]
            RT["repair_tracking.py"]
            WA["warranty.py"]
            CE["cost_estimation.py"]
            SP["spare_parts.py"]
            DD["delay_detection.py"]
            UT["utils.py"]
        end
        DBC["db_connection.py<br/>data access layer"]
    end
    DB[("MySQL database<br/>titan_watchcare")]
    UP[["uploads/<br/>watch photos"]]
    ENV[/".env<br/>DB credentials"/]
    CU & TE & AD --> MAIN
    MAIN --> CD & TD & ADD
    CD & TD & ADD --> BL
    BL --> DBC
    DBC --> DB
    UT --> UP
    ENV -.-> DBC
```

The architecture has three layers:

1. **Presentation layer** – Streamlit pages for each role.
2. **Business logic layer** – plain Python functions for rules, validation and calculations.
   Many of them (diagnosis rules, delay rules, warranty status, stock status, status
   transitions, password hashing) do not use the database at all, which makes them easy to
   test.
3. **Data access layer** – `db_connection.py`, the only place that opens MySQL connections.

## Technology stack

| Purpose | Technology |
|---|---|
| Programming language | Python 3.10+ (tested on 3.13) |
| User interface | Streamlit 1.50+ (tested on 1.68) |
| Database | MySQL 8.0+ (tested on 8.0.46) |
| Database driver | mysql-connector-python |
| Charts | Plotly Express |
| Tables | pandas DataFrames shown with `st.dataframe` |
| Image checking | Pillow |
| Configuration | python-dotenv (`.env` file) |
| Password hashing | Python `hashlib` (PBKDF2-HMAC-SHA256) |
| Testing | pytest; Playwright for the browser test and screenshots |

## Folder structure

```text
titan_watchcare/
├── app.py                      Main file: streamlit run app.py
├── init_db.py                  Creates database, tables and demo data
├── requirements.txt            Python packages for the app
├── .env.example                Template for database credentials
├── .gitignore
├── README.md
├── .streamlit/config.toml      Colour theme (from the logo) and upload limit
├── assets/                     logo.png, logo_icon.png
├── database/
│   ├── schema.sql              CREATE TABLE statements (9 tables)
│   ├── seed_data.sql           Synthetic demo data
│   └── titan_watchcare_complete.sql   schema + data in one script
├── modules/
│   ├── db_connection.py        Database connection + query helpers
│   ├── auth.py                 Login, registration, hashing, access control
│   ├── customer_dashboard.py   Customer pages + watch functions
│   ├── technician_dashboard.py Technician pages
│   ├── admin_dashboard.py      Admin pages + statistics
│   ├── diagnosis.py            Rule-based diagnosis
│   ├── repair_tracking.py      Requests, workflow, timeline
│   ├── warranty.py             Warranty records and status
│   ├── cost_estimation.py      Price list and costs
│   ├── spare_parts.py          Inventory and parts used
│   ├── delay_detection.py      Delay warning rules
│   └── utils.py                Constants, validation, uploads, formatting
├── uploads/                    Customer photos (created at runtime)
├── tests/
│   ├── test_logic.py           26 unit tests
│   └── test_database.py        23 MySQL integration tests
└── docs/                       PDFs, ER_Diagram.png, markdown/, images/, tools/
```

# Module Descriptions

| Module | Responsibility | Key functions |
|---|---|---|
| `app.py` | Entry point; page setup; database check; login check; routes each role to its dashboard | `main()`, `show_sidebar_header()` |
| `db_connection.py` | Connection settings from `.env`; parameterized query helpers; transactions | `get_connection()`, `fetch_all()`, `fetch_one()`, `execute()`, `transaction()`, `test_connection()` |
| `auth.py` | Password hashing, registration, login, logout, technician account creation, access control, login page | `hash_password()`, `verify_password()`, `authenticate()`, `register_customer()`, `create_technician_account()`, `require_role()`, `show_login_page()` |
| `customer_dashboard.py` | Watch CRUD and the six customer pages | `add_watch()`, `update_watch()`, `delete_watch()`, `page_new_request()`, `page_track_repair()`, `page_warranty()` |
| `technician_dashboard.py` | Technician dashboard, assigned requests (notes, status, parts, history), parts lookup, history | `page_assigned_requests()`, `page_parts_lookup()` |
| `admin_dashboard.py` | Statistics, request management, delay monitor, customers, technicians, spare parts, repair costs, warranties, reports | `get_dashboard_stats()`, `page_service_requests()`, `page_reports()` |
| `diagnosis.py` | Rule table and preliminary diagnosis | `DIAGNOSIS_RULES`, `build_diagnosis()`, `get_preliminary_diagnosis()` |
| `repair_tracking.py` | Creating requests, assignment, status workflow, notes, timeline display | `create_service_request()`, `assign_technician()`, `update_status()`, `is_valid_transition()`, `show_progress_tracker()` |
| `warranty.py` | Warranty status logic and records | `get_warranty_status()`, `save_warranty()`, `get_customer_warranties()` |
| `cost_estimation.py` | Price list and final cost | `get_service_cost()`, `calculate_payable_amount()`, `update_repair_cost()`, `set_final_cost()` |
| `spare_parts.py` | Inventory, compatibility, stock status, parts used in repairs | `get_stock_status()`, `is_part_compatible()`, `record_part_usage()`, `adjust_stock()` |
| `delay_detection.py` | Delay rules and workload | `assess_delay()`, `get_technician_workloads()`, `add_delay_info()` |
| `utils.py` | Shared constants, validators, image upload, formatting, small UI helpers | `validate_email()`, `validate_image_file()`, `save_uploaded_image()`, `show_result()` |
| `init_db.py` | Builds the database from the SQL files | `initialise_database()` |

# Database Design

The database `titan_watchcare` has nine tables. Full details of every column are in the
*Database Documentation*; the diagram is also saved as `docs/ER_Diagram.png`.

```mermaid
%% caption: Figure 2 – Table relationships (simplified)
erDiagram
    users ||--o| technicians : "has profile"
    users ||--o{ watches : owns
    watches ||--o| warranties : has
    watches ||--o{ service_requests : has
    technicians |o--o{ service_requests : "assigned to"
    service_requests ||--o{ repair_updates : "history"
    service_requests ||--o{ repair_parts : uses
    spare_parts ||--o{ repair_parts : "used in"
    repair_costs ||..o{ service_requests : "prices (by service name)"
```

| Table | Purpose |
|---|---|
| users | All login accounts with role and hashed password |
| technicians | Technician profile: specialization, experience, job limit, availability |
| watches | Customer watches (brand, model, unique serial number, purchase date) |
| warranties | One warranty per watch (dates, store, invoice, price) |
| repair_costs | Admin-managed price list with estimated days |
| service_requests | Repair requests with diagnosis, costs, status, notes and dates |
| repair_updates | Every status change with old/new status, note, user and time |
| spare_parts | Inventory with compatibility, quantity, minimum level, price |
| repair_parts | Parts used per repair (link table) |

# Implementation Details

## Authentication and security

* PBKDF2-HMAC-SHA256 hashing with a random 16-byte salt and 100,000 iterations; only the hash
  is stored.
* Role-based access in three layers: routing in `app.py`, `require_role()` on every dashboard,
  and `WHERE customer_id = …` / `WHERE technician_id = …` filters in every query.
* All SQL uses `%s` parameters (no string building) → protection from SQL injection.
* Input validation for email, phone, password, serial number, dates, prices and quantities.
* File-upload validation: type, size (5 MB) and real-image check with Pillow; random file
  names.
* Credentials in `.env` (ignored by Git); friendly error messages instead of crashes.

## Rule-based diagnosis

A Python dictionary maps each of the seven issue types to a possible problem, explanation,
recommended service and a warranty-covered flag. The cost comes from the `repair_costs` table,
so the admin's price changes apply immediately. If the watch's warranty is active and the fault
is a manufacturing-type fault (*Watch Not Working*, *Time Accuracy Problem*), the estimated
payable amount is ₹0.

## Repair workflow

A transition table (`ALLOWED_TRANSITIONS`) defines legal status changes. `update_status()` runs
in a transaction with a row lock, checks permission and legality, requires completion notes
before *Completed*, updates the request and writes a history row.

## Spare parts and stock safety

Recording a part locks the part row (`SELECT … FOR UPDATE`), checks stock, reduces it and
records usage in one transaction. A `CHECK (quantity_available >= 0)` constraint backs this up
in the database.

## Delay detection

Six ordered rules (finished → Normal; past expected date → Delayed; waiting for parts,
unassigned ≥ 2 days, technician at capacity, or due within one day without starting →
Potential Delay; otherwise Normal). Each result comes with a human-readable reason.

## Demo data and live data

`seed_data.sql` creates 9 users, 8 watches, 7 warranties, 6 prices, 12 spare parts, 8 service
requests in different states, 23 history rows and 3 part-usage rows. Dates are relative to the
day of installation (`CURDATE() - INTERVAL n DAY`), so the demo always shows realistic
*Delayed* and *Potential Delay* cases. Everything created afterwards – registrations, watches,
requests, technician updates, inventory and warranty changes – is stored in MySQL and every
dashboard reads it live.

## User interface

A consistent theme based on the logo colours (navy, blue, teal) is set in
`.streamlit/config.toml`. Pages use a sidebar menu, metric cards, data tables, coloured status
badges, a step tracker, tabs, forms with validation messages and Plotly charts. Animations and
heavy custom styling were avoided.

# Testing Report (Summary)

Testing was done at three levels (full details in the *Testing Report*):

| Level | Tool | Tests | Result |
|---|---|---|---|
| Unit tests (pure logic) | pytest | 26 | 26 passed |
| Integration tests (real MySQL, separate test database) | pytest | 23 | 23 passed |
| End-to-end browser test (register → submit → assign → repair → deliver → track) | Playwright | 1 full scenario, 25 screenshots | Passed |

Three usability bugs were found by the end-to-end test and fixed (a dropdown losing its
selection after a status change, success messages disappearing after refresh, and the tracker
ticking *Waiting for Parts* when it was skipped).

# Team Responsibilities

The code is split so that four students can each own an area while understanding how it
connects to the others.

| Member | Role | Owns these files | Main tasks |
|---|---|---|---|
| Member 1 | Team Lead & Database Management | `database/*.sql`, `init_db.py`, `modules/db_connection.py`, `modules/warranty.py` | Schema design, constraints, demo data, connection helpers, transactions, backups; coordinates the team and integration |
| Member 2 | Frontend & Streamlit UI | `app.py`, `modules/customer_dashboard.py`, `modules/technician_dashboard.py`, `modules/admin_dashboard.py`, `.streamlit/config.toml`, `assets/` | Page layout, navigation, forms, tables, charts, theme and logo, user messages |
| Member 3 | Backend & Python Logic | `modules/auth.py`, `diagnosis.py`, `repair_tracking.py`, `cost_estimation.py`, `spare_parts.py`, `delay_detection.py`, `utils.py` | Business rules, validation, security, workflow, stock logic, delay rules |
| Member 4 | Testing & Deployment | `tests/`, `docs/tools/`, `README.md`, `requirements.txt`, `.env.example` | Unit/integration/browser tests, installation on lab machines, documentation build, demo preparation |

## How the modules connect

```mermaid
%% caption: Figure 3 – Which module calls which
flowchart TB
    APP["app.py"] --> AUTH["auth.py"]
    APP --> CDB["customer_dashboard"] & TDB["technician_dashboard"] & ADB["admin_dashboard"]
    CDB --> DIAG["diagnosis"] & RT["repair_tracking"] & WAR["warranty"] & SPP["spare_parts"] & DEL["delay_detection"] & COST["cost_estimation"]
    TDB --> RT & SPP & DEL
    ADB --> RT & SPP & WAR & COST & DEL & AUTH
    RT --> DIAG
    DIAG --> COST & WAR
    AUTH & RT & WAR & COST & SPP & DEL & CDB & ADB --> DBC["db_connection"]
    DBC --> MYSQL[("MySQL")]
```

Rules that keep the team's work compatible:

* Only `db_connection.py` opens connections; everyone else uses `fetch_all`, `fetch_one`,
  `execute` and `transaction`.
* Action functions return `(ok, message)`; pages display it with `show_result()`.
* Issue types and statuses are defined once in `utils.py` (`ISSUE_TYPES`, `STATUS_FLOW`) and
  must match the ENUMs in `schema.sql`.
* Any change to `schema.sql` is announced by Member 1, and Member 4 re-runs the tests.

# Conclusion

TITAN WATCHCARE shows that a complete, practical service-management system can be built with a
small, beginner-friendly technology stack. Using only Python, Streamlit and MySQL, the project
delivers secure role-based access, a transparent repair workflow with a full audit trail,
instant diagnosis and cost estimates, digital warranty checking, inventory linked to repairs,
and explainable delay warnings. All information is stored in a well-structured relational
database and every dashboard reflects the live data. The modular design and the automated tests
make the system easy to understand, demonstrate and extend.

# Future Enhancements

1. **E-mail / SMS notifications** when the status changes (would remove the need to refresh).
2. **Image-based assistance** – a trained image model to suggest damage type from the photo
   (only after collecting and labelling real data).
3. **Online payments** and printable invoices (PDF) for final costs.
4. **Appointment booking** for drop-off and pickup slots.
5. **Supplier module** – automatic purchase orders when parts fall below the minimum level.
6. **Multiple service centres** with transfer of watches between branches.
7. **QR code** on the job card to open the request's tracking page.
8. **Customer feedback and ratings** for completed repairs.
9. **Password reset by e-mail** and optional two-factor authentication.
10. **Deployment** on a cloud server with HTTPS and a managed MySQL database.

# References

1. Python Software Foundation – Python documentation, <https://docs.python.org/3/>
2. Streamlit documentation, <https://docs.streamlit.io/>
3. MySQL 8.0 Reference Manual, <https://dev.mysql.com/doc/refman/8.0/en/>
4. MySQL Connector/Python Developer Guide, <https://dev.mysql.com/doc/connector-python/en/>
5. Plotly Express documentation, <https://plotly.com/python/plotly-express/>
6. Python `hashlib.pbkdf2_hmac` documentation, <https://docs.python.org/3/library/hashlib.html>
7. OWASP SQL Injection Prevention Cheat Sheet, <https://cheatsheetseries.owasp.org/>
