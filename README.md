# TITAN WATCHCARE

**Intelligent Watch Service and Lifecycle Management Platform**
A college final-year project built with **Python + Streamlit + MySQL** only.

> Independent student project for learning purposes. Not an official Titan Company product
> and not connected to any Titan systems. "TITANS" is the project team's own logo.

## Features

- Login and registration with three roles: **customer**, **technician**, **admin**
- PBKDF2-SHA256 password hashing and role-based access control
- Rule-based **preliminary watch diagnosis** with photo upload (the photo is stored for the technician and is not analysed automatically)
- Automatic **repair cost estimation** from an admin-managed price list
- **Digital warranty** records with date-based Active / Expired status
- **Repair tracking** through 6 statuses with a full time-stamped history
- **Spare parts inventory** linked to repairs, low-stock alerts, no negative stock
- Rule-based **repair delay detection** (Normal / Potential Delay / Delayed)
- Admin dashboard, management pages, charts and CSV export

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env   - then edit your MySQL password
python init_db.py               # creates database, 9 tables and demo data
streamlit run app.py            # opens http://localhost:8501
```

Demo logins (all demo emails end with `@watchcare.demo`):

| Role | Email | Password |
|---|---|---|
| Admin | admin@watchcare.demo | Admin@123 |
| Technician | ravi.tech@watchcare.demo | Tech@123 |
| Customer | anita.customer@watchcare.demo | Customer@123 |

Run the tests with `python -m pytest tests -v` (49 tests; MySQL must be running).

## Project structure

```text
app.py                  main Streamlit app (role routing)
init_db.py              database initialisation (--reset, --no-seed)
modules/                db_connection, auth, dashboards, diagnosis, repair_tracking,
                        warranty, cost_estimation, spare_parts, delay_detection, utils
database/               schema.sql, seed_data.sql, titan_watchcare_complete.sql
tests/                  unit tests + MySQL integration tests
assets/                 project logo
uploads/                customer photos (created at runtime)
docs/                   PDFs, ER_Diagram.png, editable Markdown, screenshots, doc tools
```

## Documentation (in `docs/`)

| File | Contents |
|---|---|
| User_Manual.pdf | Installation, setup and how to use every page (with real screenshots) |
| Project_Documentation.pdf | Abstract, problem, objectives, architecture, modules, team roles, conclusion |
| Backend_Explanation.pdf | How the code works, authentication, transactions, real-time data flow |
| Database_Documentation.pdf | Every table and column, ER diagram, example SQL |
| Testing_Report.pdf | 62 test cases with results, defects fixed, pytest output |
| Viva_Questions.pdf | 45 viva questions with simple answers |
| ER_Diagram.png | Database ER diagram |
| markdown/*.md | Editable sources of all documents |

To rebuild the PDFs after editing the Markdown:

```bash
pip install -r docs/tools/requirements-docs.txt
playwright install chromium
python docs/tools/generate_docs.py
```
