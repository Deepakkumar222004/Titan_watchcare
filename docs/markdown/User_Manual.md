# Introduction

TITAN WATCHCARE is a web application that connects **watch owners (customers)**,
**service technicians** and the **service-centre administrator** in one place. It runs in a
web browser, is written in **Python** with **Streamlit**, and stores everything in **MySQL**.

> This is an independent college project for learning purposes. It is not an official Titan
> Company product and it is not connected to any Titan system. "TITANS" is the project
> team's own logo.

## What each user can do

| Role | Main tasks |
|---|---|
| **Customer** | Register, add watches, raise repair requests with a photo, see a preliminary diagnosis and estimated cost, check warranty, track repair status, view service history |
| **Technician** | See assigned repairs, view customer/watch details and photos, add diagnosis notes, update status, record spare parts used, add completion notes |
| **Admin** | See dashboard statistics, manage customers and technicians, assign technicians, set final costs, manage prices, spare parts and warranties, watch for delays, view reports |

## Demo accounts

The database is filled with clearly marked **sample (demo) data** when it is first created.
All demo e-mail addresses end with `@watchcare.demo` and all demo serial numbers start with
`DEMO-`.

| Role | Email | Password |
|---|---|---|
| Admin | admin@watchcare.demo | Admin@123 |
| Technician | ravi.tech@watchcare.demo | Tech@123 |
| Technician | priya.tech@watchcare.demo | Tech@123 |
| Technician | arjun.tech@watchcare.demo | Tech@123 |
| Customer | anita.customer@watchcare.demo | Customer@123 |
| Customer | rahul.customer@watchcare.demo | Customer@123 |
| Customer | meera.customer@watchcare.demo | Customer@123 |
| Customer | vikram.customer@watchcare.demo | Customer@123 |
| Customer | sneha.customer@watchcare.demo | Customer@123 |

> **About the screenshots in this manual:** every screenshot was taken from the real, running
> application connected to MySQL, using the script `docs/tools/take_screenshots.py`. The
> script registered a new customer ("Karthik Raja"), added a watch, raised a request and
> carried it through to delivery. The watch photo that was uploaded is a simple drawing made by
> the same script for testing.

# Installation and Setup

Follow these steps once on the computer that will run the project. Commands are typed in a
terminal: **Command Prompt / PowerShell** on Windows, or **Terminal** on macOS/Linux.

## Step 1 – Install Python

1. Go to <https://www.python.org/downloads/> and download **Python 3.10 or newer**
   (the project was tested with Python 3.13).
2. Run the installer. **On Windows, tick "Add python.exe to PATH"** on the first screen.
3. Check it worked:

```bash
python --version
```

You should see something like `Python 3.13.x`. (On macOS/Linux you may need `python3`
instead of `python` in every command.)

## Step 2 – Install MySQL

1. Go to <https://dev.mysql.com/downloads/installer/> (Windows) or
   <https://dev.mysql.com/downloads/mysql/> (macOS/Linux) and install
   **MySQL Community Server 8.0 or newer**.
2. During installation, choose a **root password** and write it down.
3. (Optional) Install **MySQL Workbench** if you want a graphical tool to look at the tables.
4. Make sure the MySQL service is running. Check from a terminal:

```bash
mysql --version
mysql -u root -p
```

Type your root password. If you see the `mysql>` prompt, MySQL works. Type `exit` to leave.

## Step 3 – Open the project folder

Unzip the project and open a terminal **inside** the `titan_watchcare` folder (the folder
that contains `app.py`):

```bash
cd path/to/titan_watchcare
```

## Step 4 – (Recommended) Create a virtual environment

A virtual environment keeps this project's packages separate from other projects.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

## Step 5 – Install the dependencies

```bash
pip install -r requirements.txt
```

This installs `streamlit`, `mysql-connector-python`, `python-dotenv`, `pandas`, `plotly`
and `Pillow`.

## Step 6 – Create a database user (optional but recommended)

You can use the MySQL `root` account. Using a separate account is safer. In `mysql -u root -p`:

```sql
CREATE USER 'watchcare_user'@'localhost' IDENTIFIED BY 'ChooseAStrongPassword1';
GRANT ALL PRIVILEGES ON titan_watchcare.* TO 'watchcare_user'@'localhost';
GRANT ALL PRIVILEGES ON titan_watchcare_test.* TO 'watchcare_user'@'localhost';
FLUSH PRIVILEGES;
```

(The second GRANT is only needed for the automatic tests, which use a separate test database.)

You do **not** need to create the database itself – `init_db.py` does that in Step 8.

## Step 7 – Configure the database credentials

The password is never written in the Python code. It is kept in a file called `.env`.

1. Copy the example file:

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

2. Open `.env` in any text editor and fill in your details:

```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=watchcare_user          # or root
DB_PASSWORD=ChooseAStrongPassword1
DB_NAME=titan_watchcare
```

`.env` is listed in `.gitignore`, so it will not be uploaded if you use Git.

## Step 8 – Create the database and tables

```bash
python init_db.py
```

Expected output:

```text
Database 'titan_watchcare' is ready.
All 9 tables are ready: users, technicians, watches, warranties, repair_costs,
service_requests, repair_updates, spare_parts, repair_parts
Demo data inserted (9 users, 8 watches, 8 service requests, 12 spare parts).

Done! Start the app with:  streamlit run app.py
```

Useful options:

| Command | What it does |
|---|---|
| `python init_db.py` | Create database + tables; add demo data only if there are no users |
| `python init_db.py --reset` | **Delete** the database and build it again with fresh demo data |
| `python init_db.py --no-seed` | Create tables without demo data |

Prefer MySQL Workbench? Open and run `database/titan_watchcare_complete.sql` instead; it does
the same thing.

## Step 9 – Start the application

```bash
streamlit run app.py
```

Your browser opens automatically at **http://localhost:8501**. If it does not, open that
address yourself. To stop the app, press **Ctrl + C** in the terminal.

## Step 10 – (Optional) Run the automatic tests

```bash
python -m pytest tests -v
```

All 49 tests should pass. See the *Testing Report* for details.

# Logging In and Registering

The first page has two tabs: **Login** and **Customer Registration**. Click *Demo accounts* to
see the sample logins.

![Login page](../images/screenshots/01_login_page.png)

*Figure: Login page with the project logo and demo accounts*

## Registering as a new customer

1. Click the **Customer Registration** tab.
2. Enter your full name, email, 10-digit mobile number (starting with 6, 7, 8 or 9) and a
   password (at least 8 characters with at least one letter and one number).
3. Type the password again and click **Create account**.
4. A green message confirms the account was created. Go back to **Login**.

![Customer registration](../images/screenshots/02_customer_registration.png)

*Figure: Successful customer registration*

Only customers can register themselves. Technician accounts are created by the admin.

## Logging in and out

Enter your email and password and click **Login**. The app opens the dashboard that matches
your role. Your name, role and a **Logout** button are shown at the top of the left sidebar,
under the logo. The **Navigation** list in the sidebar shows only the pages your role is
allowed to use.

If you see *Invalid email or password*, check the spelling. If you see *This account has been
deactivated*, ask the admin to re-activate it.

# Customer Guide

## Dashboard

Shows how many watches you have, your active and completed repairs, active warranties and a
table of active requests with a delay warning. Click **Refresh data** to load the latest
information from the database.

![New customer dashboard](../images/screenshots/03_customer_dashboard_new.png)

*Figure: Dashboard of a brand-new customer (no watches yet)*

![Demo customer dashboard](../images/screenshots/25_customer_dashboard_demo.png)

*Figure: Dashboard of demo customer Anita Rao, with an active repair that is waiting for parts*

## My Watches – add and manage watches

1. Open **My Watches** and click **Register a new watch**.
2. Enter brand, model, serial number (4–50 letters, numbers or hyphens) and purchase date.
3. Click **Save watch**.

A serial number can only be registered once in the whole system. Under the table you can
select a watch to **Update** its brand, model or purchase date, or **Delete** it (only allowed
if the watch has no repair history).

![Add a watch](../images/screenshots/04_customer_add_watch.png)

*Figure: A watch registered successfully*

## New Repair Request – diagnosis, cost and photo

1. Open **New Repair Request**.
2. Choose the **watch** and **what the problem is** (Battery Problem, Watch Not Working,
   Broken Glass, Strap Damage, Time Accuracy Problem, Water Damage or Other).
3. The **Preliminary Diagnosis** box updates immediately. It shows the possible problem, a
   simple explanation, the recommended service, the **estimated cost**, your **warranty
   status** and the **estimated amount payable**.
4. Optionally describe the problem and **upload a photo** (JPG/PNG, maximum 5 MB).
5. Click **Submit repair request**. You receive a request number, e.g. *#9*.

![Diagnosis and photo upload](../images/screenshots/05_new_request_diagnosis.png)

*Figure: Rule-based preliminary diagnosis with estimated cost and photo upload*

![Request submitted](../images/screenshots/06_request_submitted.png)

*Figure: Confirmation after submitting*

**Important to understand:**

* The diagnosis is **rule-based**: it comes from the issue you selected, not from analysing
  the photo. The photo is stored so the technician can see it.
* It is a **preliminary** diagnosis. The technician will inspect the watch and confirm it.
* The cost is an **estimate**. The final cost may change after inspection (for example if
  spare parts are needed).
* If your warranty is **Active** and the issue is a manufacturing-type fault (*Watch Not
  Working* or *Time Accuracy Problem*), the estimated payable amount is ₹0.

## Track Repair

Select a request to see:

* a **status tracker** with the six stages: Request Submitted → Assigned → Under Repair →
  (Waiting for Parts) → Completed → Delivered. A green tick means done, the orange diamond is
  the current stage, and a grey dash means the optional *Waiting for Parts* stage was skipped;
* the **delay check** (Normal, Potential Delay or Delayed) with the reason;
* the technician's name, expected completion date, costs and technician notes;
* your uploaded photo;
* the full **status history**: who changed the status, when, and their note.

![Tracking a new request](../images/screenshots/07_track_repair_submitted.png)

*Figure: A request that has just been submitted*

![Tracking a delivered request](../images/screenshots/22_customer_track_delivered.png)

*Figure: The same request after the technician and admin finished it*

The page does not update by itself. Click **Refresh status** to load the newest changes from
the database.

## Warranty

Shows every watch with its warranty status (**Active**, **Expired** or **Not Registered**),
start and expiry dates, days remaining, store and invoice number, and what the warranty covers.
Warranty records are entered by the admin.

![Warranty page](../images/screenshots/24_customer_warranty.png)

*Figure: One active and one expired warranty for demo customer Anita Rao*

## Service History

Lists all completed and delivered repairs, the total final cost, technician notes and the
spare parts used in each repair.

![Service history](../images/screenshots/23_customer_service_history.png)

*Figure: Service history with parts used*

# Technician Guide

Log in with a technician account, for example `priya.tech@watchcare.demo` / `Tech@123`.

## Dashboard

Shows your active jobs, jobs waiting for parts, jobs that are delayed or at risk, and repairs
completed this month, with a table of active jobs.

![Technician dashboard](../images/screenshots/16_technician_dashboard.png)

*Figure: Technician dashboard*

## Assigned Requests

1. Select a request from the list (only requests assigned to **you** appear).
2. Read the customer's contact details, the watch, the reported issue, the customer's
   description, the preliminary diagnosis and the uploaded photo.
3. Use the four tabs at the bottom:

| Tab | What you can do |
|---|---|
| **Diagnosis & Completion Notes** | Write what you found and what work you did. Click *Save notes*. Completion notes are required before you can mark a repair *Completed*. |
| **Update Status** | Choose the next status and add an optional note for the customer. Only valid next steps are offered (e.g. Assigned → Under Repair or Waiting for Parts). |
| **Spare Parts** | See parts compatible with this watch and their stock, record a part used (stock goes down automatically), or remove a wrongly recorded part (stock goes back up). |
| **History** | See every status change for this request. |

![Request details](../images/screenshots/17_technician_request_details.png)

*Figure: Request details with the customer's photo*

![Saving notes](../images/screenshots/18_technician_notes.png)

*Figure: Diagnosis and completion notes saved*

![Recording a part](../images/screenshots/19_technician_spare_parts.png)

*Figure: Spare part SP-003 recorded; the compatible parts table shows the reduced stock*

![History](../images/screenshots/20_technician_status_history.png)

*Figure: Status history after marking the repair Completed*

If a part is not in stock, the app refuses to record it (stock can never go below zero) and
suggests setting the status to **Waiting for Parts**.

## Spare Parts Lookup

Type a watch brand and model to see all compatible parts (including *All Models* parts) and
their stock status.

## Service History

Lists all repairs you have completed or delivered.

# Admin Guide

Log in with `admin@watchcare.demo` / `Admin@123`. The admin has nine pages.

## Dashboard

Eight live statistics (customers, technicians, total and active requests, unassigned requests,
delayed / potential-delay requests, low-stock parts, revenue from completed repairs), charts of
requests by status and by issue type, and a low-stock warning.

![Admin dashboard](../images/screenshots/08_admin_dashboard.png)

*Figure: Admin dashboard – all values come from MySQL*

## Service Requests

1. Filter by status if needed and look at the table of all requests.
2. **Select a request to manage**. Its details, photo and delay check are shown.
3. Use the tabs:

| Tab | What you can do |
|---|---|
| **Assign Technician** | Choose an available technician (their current workload is shown, e.g. 1/5 active jobs) and the expected completion date, then click *Assign technician*. The status becomes *Assigned*. You can also re-assign. |
| **Status** | Move the request forward, e.g. *Completed → Delivered* when the customer collects the watch. |
| **Final Cost** | Enter the final amount. The suggested value is service cost + parts (₹0 if covered by warranty). |
| **Parts Used** | See the spare parts recorded by the technician. |
| **History** | The full status timeline. |

![Assign a technician](../images/screenshots/09_admin_assign_technician.png)

*Figure: Assigning a technician to the new request*

## Delay Monitor

All active repairs, sorted with the most serious first, each marked **Normal**,
**Potential Delay** or **Delayed** with the reason. Open *How is the delay warning
calculated?* to see the rules.

![Delay monitor](../images/screenshots/11_admin_delay_monitor.png)

*Figure: Rule-based delay detection*

## Customers

Search customers by name, email or phone, see how many watches and requests each has, edit
the name and phone, and **deactivate** an account (a deactivated user cannot log in; their
history is kept).

![Customers](../images/screenshots/14_admin_customers.png)

*Figure: Customer management*

## Technicians

See all technicians and their workload. **Add Technician** creates the login account and the
technician profile together. **Edit Technician** changes specialization, experience, maximum
active jobs, availability and account status.

![Technicians](../images/screenshots/15_admin_technicians.png)

*Figure: Technician management*

## Spare Parts

The inventory with the stock status of every part and a low-stock alert. Tabs let you **Add**,
**Edit**, **Update Stock** (positive number adds, negative removes, never below zero) and
**Delete** parts. A part that has been used in a repair cannot be deleted; set its quantity to
0 instead.

![Spare parts](../images/screenshots/12_admin_spare_parts.png)

*Figure: Spare parts inventory with stock status*

## Repair Costs

The price list. Select a service to change its price, estimated days or description, or add a
new service. New prices are used immediately for new estimates.

![Repair costs](../images/screenshots/13_admin_repair_costs.png)

*Figure: Repair cost management*

## Warranties

All watches with their warranty status. Select a watch to add or update its warranty (start
date, expiry date, store, invoice number, price, notes), or delete the record. The start date
cannot be before the purchase date and the expiry date must be after the start date.

![Warranties](../images/screenshots/10_admin_warranties.png)

*Figure: Warranty record created for the new customer's watch*

## Reports

Charts for technician workload, new requests per day, revenue by service and spare-parts usage,
plus a button to **download all service requests as a CSV file** (opens in Excel).

![Reports](../images/screenshots/21_admin_reports.png)

*Figure: Reports page*

# Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `'streamlit' is not recognized` / `command not found` | Packages not installed, or virtual environment not active | Activate `.venv` and run `pip install -r requirements.txt` |
| `python` opens the Microsoft Store (Windows) | Python not on PATH | Reinstall Python and tick "Add python.exe to PATH" |
| App shows **Cannot connect to the MySQL database** | MySQL not running, or wrong `.env` values | Start the MySQL service; check `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` |
| `Access denied for user ...` | Wrong user or password | Fix `.env`; test with `mysql -u <user> -p` |
| `Unknown database 'titan_watchcare'` | Database not created yet | Run `python init_db.py` |
| `Can't connect to MySQL server on 'localhost:3306'` | MySQL stopped or on another port | Start MySQL; set `DB_PORT` in `.env` |
| `ModuleNotFoundError: No module named 'modules'` | Command run from the wrong folder | `cd` into the folder that contains `app.py` |
| Port 8501 already in use | App already running in another terminal | Close it, or run `streamlit run app.py --server.port 8502` |
| Demo login fails after experimenting | Demo data was changed or deleted | `python init_db.py --reset` (deletes all data) |
| Photo upload rejected | Not JPG/PNG, larger than 5 MB, or not a real image | Use a JPG/PNG photo under 5 MB |
| Page shows old information | Pages only update when they re-run | Click **Refresh**, or switch pages |

# Quick Checklist

Use this list to confirm the project works after installation:

1. `python init_db.py` prints "Demo data inserted".
2. `streamlit run app.py` opens the login page with the TITANS logo.
3. Admin, technician and customer demo logins each open a different dashboard.
4. A new customer can register, log in, add a watch and submit a request with a photo.
5. The admin sees the new request and can assign a technician.
6. The technician sees it, adds notes, records a part and marks it Completed.
7. The admin marks it Delivered and saves a final cost.
8. The customer clicks Refresh on Track Repair and sees *Delivered* with the full history.
9. `python -m pytest tests -v` shows 49 passed.
