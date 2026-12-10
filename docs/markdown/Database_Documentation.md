# Database Overview

TITAN WATCHCARE stores **all** of its information in one MySQL database called `titan_watchcare`
(the name comes from `DB_NAME` in the `.env` file). Nothing shown on any dashboard is hard-coded:
every number, table and chart is read from these tables each time a page runs.

| Item | Value |
|---|---|
| Database server | MySQL 8.0 or newer (tested on MySQL 8.0.46) |
| Database name | `titan_watchcare` |
| Character set | `utf8mb4` (supports ₹ and all Indian languages) |
| Number of tables | 9 |
| Python driver | `mysql-connector-python` |
| Schema file | `database/schema.sql` |
| Demo data file | `database/seed_data.sql` |
| All-in-one script | `database/titan_watchcare_complete.sql` |
| Created by | `python init_db.py` |

The 9 tables are:

| # | Table | Stores |
|---|---|---|
| 1 | `users` | Every person who can log in: customers, technicians and the admin |
| 2 | `technicians` | Extra details for users whose role is technician |
| 3 | `watches` | Watches registered by customers |
| 4 | `warranties` | One warranty record per watch |
| 5 | `repair_costs` | The price list for each type of service |
| 6 | `service_requests` | Repair requests raised by customers |
| 7 | `repair_updates` | History of every status change (the timeline) |
| 8 | `spare_parts` | Spare parts inventory |
| 9 | `repair_parts` | Which spare parts were used in which repair |

> **Simple idea to remember:** a *customer* (users) owns *watches*; a watch can have one
> *warranty* and many *service requests*; each request is handled by one *technician*, has many
> *status updates*, and can use many *spare parts* (through `repair_parts`).

# ER Diagram

The Entity-Relationship (ER) diagram below shows every table, its columns and how the tables
are connected. The same picture is saved as `docs/ER_Diagram.png`.

```mermaid
%% caption: Figure 1 – ER diagram of the titan_watchcare database
%% ER_DIAGRAM
erDiagram
    users ||--o| technicians : "has profile"
    users ||--o{ watches : "owns"
    watches ||--o| warranties : "has"
    watches ||--o{ service_requests : "has"
    technicians |o--o{ service_requests : "is assigned"
    service_requests ||--o{ repair_updates : "has history"
    users ||--o{ repair_updates : "performs"
    service_requests ||--o{ repair_parts : "uses"
    spare_parts ||--o{ repair_parts : "is used in"
    users ||--o{ repair_parts : "records"
    repair_costs ||..o{ service_requests : "prices (by service name)"

    users {
        INT user_id PK
        VARCHAR(100) full_name
        VARCHAR(120) email UK
        VARCHAR(15) phone
        VARCHAR(255) password_hash
        ENUM role
        BOOLEAN is_active
        DATETIME created_at
    }
    technicians {
        INT technician_id PK
        INT user_id FK,UK
        VARCHAR(100) specialization
        INT experience_years
        INT max_active_jobs
        BOOLEAN is_available
    }
    watches {
        INT watch_id PK
        INT customer_id FK
        VARCHAR(50) brand
        VARCHAR(100) model
        VARCHAR(50) serial_number UK
        DATE purchase_date
        DATETIME created_at
    }
    warranties {
        INT warranty_id PK
        INT watch_id FK,UK
        DATE warranty_start_date
        DATE warranty_expiry_date
        VARCHAR(100) purchase_store
        VARCHAR(50) invoice_number
        DECIMAL purchase_price
        VARCHAR(255) notes
        DATETIME updated_at
    }
    service_requests {
        INT request_id PK
        INT watch_id FK
        INT technician_id FK
        ENUM issue_type
        TEXT issue_description
        VARCHAR(255) image_path
        VARCHAR(255) possible_problem
        VARCHAR(100) recommended_service
        DECIMAL estimated_cost
        DECIMAL final_cost
        BOOLEAN warranty_covered
        ENUM status
        TEXT diagnosis_notes
        TEXT completion_notes
        DATE expected_completion_date
        DATETIME created_at
        DATETIME updated_at
        DATETIME completed_at
    }
    repair_updates {
        INT update_id PK
        INT request_id FK
        VARCHAR(30) old_status
        VARCHAR(30) new_status
        VARCHAR(255) note
        INT updated_by FK
        DATETIME updated_at
    }
    repair_costs {
        INT cost_id PK
        VARCHAR(100) service_name UK
        DECIMAL base_cost
        INT estimated_days
        VARCHAR(255) description
        DATETIME updated_at
    }
    spare_parts {
        INT part_id PK
        VARCHAR(20) part_code UK
        VARCHAR(100) part_name
        VARCHAR(100) compatible_model
        INT quantity_available
        INT minimum_stock_level
        DECIMAL unit_price
    }
    repair_parts {
        INT repair_part_id PK
        INT request_id FK
        INT part_id FK
        INT quantity_used
        DECIMAL unit_price_at_use
        INT added_by FK
        DATETIME added_at
    }
```

**How to read the diagram symbols**

| Symbol | Meaning |
|---|---|
| `PK` | Primary Key – uniquely identifies each row |
| `FK` | Foreign Key – points to the primary key of another table |
| `UK` | Unique Key – no two rows can have the same value |
| `||` | exactly one |
| `o|` | zero or one |
| `o{` | zero or many |
| solid line | real foreign key |
| dotted line | logical link without a foreign key (repair_costs → service_requests) |

`repair_costs` has no foreign key, so its line in the diagram is **dotted**. It is linked to
`service_requests` *by value*: the column
`service_requests.recommended_service` contains a `repair_costs.service_name` such as
"Glass Replacement". The estimated cost is copied into the request when it is created, so later
price changes do not change old requests.

## Relationships in plain English

| Relationship | Type | Implemented by |
|---|---|---|
| A user (role technician) has one technician profile | One-to-one | `technicians.user_id` → `users.user_id` (UNIQUE) |
| A customer owns many watches | One-to-many | `watches.customer_id` → `users.user_id` |
| A watch has at most one warranty | One-to-one | `warranties.watch_id` → `watches.watch_id` (UNIQUE) |
| A watch has many service requests | One-to-many | `service_requests.watch_id` → `watches.watch_id` |
| A technician handles many requests (a request may have no technician yet) | One-to-many, optional | `service_requests.technician_id` → `technicians.technician_id` (NULL allowed) |
| A request has many status updates | One-to-many | `repair_updates.request_id` → `service_requests.request_id` |
| Each status update was made by one user | Many-to-one | `repair_updates.updated_by` → `users.user_id` |
| Requests and spare parts | Many-to-many | link table `repair_parts` (`request_id`, `part_id`) |

## What happens when a row is deleted (ON DELETE rules)

| Foreign key | Rule | Effect |
|---|---|---|
| `technicians.user_id` | CASCADE | Deleting a user also deletes their technician profile |
| `watches.customer_id` | CASCADE | Deleting a customer deletes their watches |
| `warranties.watch_id` | CASCADE | Deleting a watch deletes its warranty |
| `service_requests.watch_id` | CASCADE | Deleting a watch deletes its requests |
| `service_requests.technician_id` | SET NULL | Deleting a technician makes their requests "unassigned" |
| `repair_updates.request_id`, `repair_parts.request_id` | CASCADE | Deleting a request deletes its history and part lines |
| `repair_parts.part_id` | RESTRICT (default) | A spare part that was used in a repair **cannot** be deleted |

To protect history, the application itself never deletes users (the admin *deactivates* them),
and a customer can only delete a watch that has no service requests
(`delete_watch()` in `modules/customer_dashboard.py`).

# Table-by-Table Explanation

## 1. users

**Purpose:** one row for every person who can log in. The `role` column decides which dashboard
they see.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `user_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique number for each user |
| `full_name` | VARCHAR(100) | NOT NULL | Person's name |
| `email` | VARCHAR(120) | NOT NULL, UNIQUE | Login ID (stored in lower case) |
| `phone` | VARCHAR(15) | NOT NULL | 10-digit mobile number |
| `password_hash` | VARCHAR(255) | NOT NULL | PBKDF2-SHA256 hash – **never** the real password |
| `role` | ENUM('customer','technician','admin') | NOT NULL | Decides access rights |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | FALSE = account deactivated, cannot log in |
| `created_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When the account was created |

Example of a stored password hash (format `algorithm$iterations$salt$hash`):
`pbkdf2_sha256$100000$3a28ac2bec8a649c34253b9aa3d618ab$004eecc095c7...`

## 2. technicians

**Purpose:** information that only technicians have. Keeping it in a separate table avoids
empty columns in `users` for customers and the admin.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `technician_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Technician number (used in service_requests) |
| `user_id` | INT | NOT NULL, UNIQUE, FOREIGN KEY → users | The login account of this technician |
| `specialization` | VARCHAR(100) | NOT NULL | e.g. "Movement & Battery" |
| `experience_years` | INT | NOT NULL, DEFAULT 0, CHECK ≥ 0 | Years of experience |
| `max_active_jobs` | INT | NOT NULL, DEFAULT 5, CHECK > 0 | Workload limit used by delay detection |
| `is_available` | BOOLEAN | NOT NULL, DEFAULT TRUE | Only available technicians can be assigned |

## 3. watches

**Purpose:** the watches each customer registers.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `watch_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Watch number |
| `customer_id` | INT | NOT NULL, FOREIGN KEY → users | Owner of the watch |
| `brand` | VARCHAR(50) | NOT NULL | e.g. Titan, Fastrack, Sonata |
| `model` | VARCHAR(100) | NOT NULL | e.g. Edge Ceramic |
| `serial_number` | VARCHAR(50) | NOT NULL, UNIQUE | The same watch cannot be registered twice |
| `purchase_date` | DATE | NOT NULL | Cannot be in the future (checked in Python) |
| `created_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When it was registered |

## 4. warranties

**Purpose:** digital warranty card for a watch. Entered and updated by the admin.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `warranty_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Warranty number |
| `watch_id` | INT | NOT NULL, UNIQUE, FOREIGN KEY → watches | One warranty per watch |
| `warranty_start_date` | DATE | NOT NULL | Usually the purchase date |
| `warranty_expiry_date` | DATE | NOT NULL, CHECK ≥ start date | Last day of cover |
| `purchase_store` | VARCHAR(100) | NOT NULL | Where it was bought |
| `invoice_number` | VARCHAR(50) | NOT NULL | Bill / invoice number |
| `purchase_price` | DECIMAL(10,2) | NOT NULL, DEFAULT 0, CHECK ≥ 0 | Price paid |
| `notes` | VARCHAR(255) | NULL | Optional remarks |
| `updated_at` | DATETIME | auto-updated on every change | Last change time |

**Warranty status is not stored.** The model, serial number and purchase date are also not
repeated here – they are read from `watches` with a JOIN. Status is calculated every time by
`get_warranty_status()` in `modules/warranty.py`:

| Condition | Status |
|---|---|
| No row in `warranties` for the watch | Not Registered |
| today ≤ `warranty_expiry_date` | Active |
| today > `warranty_expiry_date` | Expired |

Because it is calculated, a warranty automatically becomes "Expired" the day after its expiry
date, with no update needed.

## 5. repair_costs

**Purpose:** the price list. The admin can change prices; new estimates use the new prices
immediately.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `cost_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Price-list row number |
| `service_name` | VARCHAR(100) | NOT NULL, UNIQUE | e.g. "Battery Replacement" |
| `base_cost` | DECIMAL(10,2) | NOT NULL, CHECK ≥ 0 | Price in rupees |
| `estimated_days` | INT | NOT NULL, DEFAULT 3, CHECK > 0 | Used to set the expected completion date |
| `description` | VARCHAR(255) | NULL | Short explanation |
| `updated_at` | DATETIME | auto-updated | Last price change |

Initial prices (from `seed_data.sql`):

| Service | Base cost | Days |
|---|---|---|
| Battery Replacement | ₹500 | 1 |
| Strap Replacement | ₹800 | 2 |
| Glass Replacement | ₹1,200 | 3 |
| Movement Repair | ₹2,000 | 7 |
| Water Damage Service | ₹1,500 | 5 |
| General Inspection | ₹300 | 2 |

"General Inspection" was added for the issue type *Other*, which needs a price too.

## 6. service_requests

**Purpose:** the centre of the system – one row for each repair request.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `request_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Request number shown as "#9" |
| `watch_id` | INT | NOT NULL, FOREIGN KEY → watches | Which watch (and so which customer) |
| `technician_id` | INT | NULL, FOREIGN KEY → technicians | NULL until the admin assigns someone |
| `issue_type` | ENUM(7 issue types) | NOT NULL | Battery Problem, Watch Not Working, Broken Glass, Strap Damage, Time Accuracy Problem, Water Damage, Other |
| `issue_description` | TEXT | NULL | Customer's own words |
| `image_path` | VARCHAR(255) | NULL | e.g. `uploads/req_3f9a…png` (the file is in the uploads folder) |
| `possible_problem` | VARCHAR(255) | NOT NULL | From the diagnosis rules |
| `recommended_service` | VARCHAR(100) | NOT NULL | Matches a `repair_costs.service_name` |
| `estimated_cost` | DECIMAL(10,2) | NOT NULL, CHECK ≥ 0 | Price copied from repair_costs at creation |
| `final_cost` | DECIMAL(10,2) | NULL, CHECK ≥ 0 | Set by the admin after the repair |
| `warranty_covered` | BOOLEAN | NOT NULL, DEFAULT FALSE | TRUE = free repair expected under warranty |
| `status` | ENUM(6 statuses) | NOT NULL, DEFAULT 'Request Submitted' | Current status |
| `diagnosis_notes` | TEXT | NULL | Technician's findings |
| `completion_notes` | TEXT | NULL | Work done (required before "Completed") |
| `expected_completion_date` | DATE | NULL | today + estimated_days; admin can change it |
| `created_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Submission time |
| `updated_at` | DATETIME | auto-updated | Last change |
| `completed_at` | DATETIME | NULL | Set when status becomes Completed |

There is no `customer_id` column here: the customer is found through the watch
(`service_requests → watches → users`). This avoids storing the same fact twice.

## 7. repair_updates

**Purpose:** the history (audit trail) of a request. A new row is added for **every** status
change, so the customer can see a timeline.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `update_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Update number |
| `request_id` | INT | NOT NULL, FOREIGN KEY → service_requests | Which request |
| `old_status` | VARCHAR(30) | NULL | Status before (NULL for the first row) |
| `new_status` | VARCHAR(30) | NOT NULL | Status after |
| `note` | VARCHAR(255) | NULL | e.g. "Assigned to Priya Sharma" |
| `updated_by` | INT | NOT NULL, FOREIGN KEY → users | Who made the change |
| `updated_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When |

## 8. spare_parts

**Purpose:** the inventory.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `part_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Internal number |
| `part_code` | VARCHAR(20) | NOT NULL, UNIQUE | Part ID shown to users, e.g. SP-003 |
| `part_name` | VARCHAR(100) | NOT NULL | e.g. Sapphire Glass 38mm |
| `compatible_model` | VARCHAR(100) | NOT NULL | "All Models" or a model name such as "Titan Edge" |
| `quantity_available` | INT | NOT NULL, DEFAULT 0, **CHECK ≥ 0** | Stock can never be negative |
| `minimum_stock_level` | INT | NOT NULL, DEFAULT 5, CHECK ≥ 0 | Below or equal to this = low stock |
| `unit_price` | DECIMAL(10,2) | NOT NULL, CHECK ≥ 0 | Price of one unit |

**Stock status is calculated** by `get_stock_status()` in `modules/spare_parts.py`:
quantity 0 → *Out of Stock*; quantity ≤ minimum level → *Low Stock*; otherwise *In Stock*.

**Compatibility** is checked by `is_part_compatible()`: a part fits if its compatible model is
"All Models", or if the text (e.g. "Titan Edge") appears inside the watch's
"brand model" (e.g. "Titan Edge Ceramic").

## 9. repair_parts

**Purpose:** link table for the many-to-many relationship between repairs and parts.

| Column | Data type | Constraints | Description |
|---|---|---|---|
| `repair_part_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Line number |
| `request_id` | INT | NOT NULL, FOREIGN KEY → service_requests | The repair |
| `part_id` | INT | NOT NULL, FOREIGN KEY → spare_parts | The part |
| `quantity_used` | INT | NOT NULL, CHECK > 0 | How many units |
| `unit_price_at_use` | DECIMAL(10,2) | NOT NULL | Price at the time of use (keeps old bills correct if the price changes later) |
| `added_by` | INT | NOT NULL, FOREIGN KEY → users | Technician who recorded it |
| `added_at` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | When |

`UNIQUE (request_id, part_id)` means one line per part per repair; using the same part again
increases `quantity_used` instead of adding a second line.

# How Data Is Stored – A Worked Example

This is exactly what happened in the database while the documentation screenshots were taken
(request #9, customer *Karthik Raja*).

**1. Registration** – one row in `users`:

| user_id | full_name | email | role | password_hash |
|---|---|---|---|---|
| 10 | Karthik Raja | karthik.student@example.com | customer | pbkdf2_sha256$100000$… |

**2. Watch registration** – one row in `watches`:

| watch_id | customer_id | brand | model | serial_number |
|---|---|---|---|---|
| 9 | 10 | Titan | Edge Ceramic | KR-EDGE-2026 |

**3. Repair request** – one row in `service_requests` plus the first `repair_updates` row,
saved together in one transaction:

| request_id | watch_id | issue_type | recommended_service | estimated_cost | status | image_path |
|---|---|---|---|---|---|---|
| 9 | 9 | Broken Glass | Glass Replacement | 1200.00 | Request Submitted | uploads/req_….png |

**4. Every later change adds a history row** – final content of `repair_updates` for request 9:

| old_status | new_status | note | updated_by |
|---|---|---|---|
| NULL | Request Submitted | Request created by customer | 10 (Karthik) |
| Request Submitted | Assigned | Assigned to Priya Sharma | 1 (Admin) |
| Assigned | Under Repair | Inspection started | 3 (Priya) |
| Under Repair | Completed | Ready for pickup | 3 (Priya) |
| Completed | Delivered | Handed over to customer | 1 (Admin) |

**5. Spare part used** – one row in `repair_parts` (request 9, part SP-003, quantity 1,
₹900) and `spare_parts.quantity_available` for SP-003 went down from 2 to 1.

**6. Final cost** – the admin saved ₹2,100 (₹1,200 service + ₹900 glass) in
`service_requests.final_cost`.

# Example SQL Queries

These are real queries taken from (or matching) the Python code. In Python, the values are
always passed separately with `%s` placeholders.

## INSERT – add a new row

```sql
-- Register a watch (modules/customer_dashboard.py → add_watch)
INSERT INTO watches (customer_id, brand, model, serial_number, purchase_date)
VALUES (5, 'Titan', 'Nebula', 'TN-2026-0001', '2026-01-10');

-- Add a spare part (modules/spare_parts.py → add_part)
INSERT INTO spare_parts (part_code, part_name, compatible_model,
                         quantity_available, minimum_stock_level, unit_price)
VALUES ('SP-013', 'Crown Tube', 'All Models', 10, 3, 250.00);
```

## SELECT – read rows

```sql
-- All watches of one customer
SELECT watch_id, brand, model, serial_number, purchase_date
FROM watches WHERE customer_id = 5 ORDER BY watch_id;

-- Requests with customer and technician names (JOIN of 5 tables)
SELECT sr.request_id, cu.full_name AS customer, w.brand, w.model,
       sr.issue_type, sr.status, tu.full_name AS technician
FROM service_requests sr
JOIN watches w          ON w.watch_id = sr.watch_id
JOIN users cu           ON cu.user_id = w.customer_id
LEFT JOIN technicians t ON t.technician_id = sr.technician_id
LEFT JOIN users tu      ON tu.user_id = t.user_id
ORDER BY sr.created_at DESC;

-- Low-stock parts
SELECT part_code, part_name, quantity_available, minimum_stock_level
FROM spare_parts WHERE quantity_available <= minimum_stock_level;

-- Technician workload (active jobs per technician)
SELECT t.technician_id, t.max_active_jobs, COUNT(sr.request_id) AS active_jobs
FROM technicians t
LEFT JOIN service_requests sr
       ON sr.technician_id = t.technician_id
      AND sr.status NOT IN ('Completed', 'Delivered')
GROUP BY t.technician_id, t.max_active_jobs;

-- Timeline of one request
SELECT ru.new_status, ru.note, ru.updated_at, u.full_name
FROM repair_updates ru JOIN users u ON u.user_id = ru.updated_by
WHERE ru.request_id = 9 ORDER BY ru.updated_at;
```

## UPDATE – change rows

```sql
-- Admin changes a price (modules/cost_estimation.py → update_repair_cost)
UPDATE repair_costs SET base_cost = 1350.00, estimated_days = 3
WHERE cost_id = 3;

-- Customer edits their own watch; "AND customer_id" blocks editing other people's watches
UPDATE watches SET brand = 'Titan', model = 'Edge Ceramic', purchase_date = '2026-01-10'
WHERE watch_id = 1 AND customer_id = 5;

-- Reduce stock safely (only if enough is available)
UPDATE spare_parts SET quantity_available = quantity_available - 1
WHERE part_id = 3;
```

## DELETE – remove rows

```sql
-- Delete a warranty record (modules/warranty.py → delete_warranty)
DELETE FROM warranties WHERE warranty_id = 7;

-- Delete a spare part. Fails with error 1451 if the part was used in any repair,
-- because repair_parts.part_id still refers to it (foreign key protection).
DELETE FROM spare_parts WHERE part_id = 13;
```

## A transaction – several changes as one unit

```sql
-- What update_status() does when a technician marks request 1 "Completed"
START TRANSACTION;
SELECT status, technician_id, completion_notes
  FROM service_requests WHERE request_id = 1 FOR UPDATE;   -- lock the row
UPDATE service_requests SET status = 'Completed', completed_at = NOW()
 WHERE request_id = 1;
INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by)
VALUES (1, 'Under Repair', 'Completed', 'Ready for pickup', 2);
COMMIT;      -- or ROLLBACK if anything failed
```

# Normalisation and Design Choices

* **No repeated data.** Customer names live only in `users`; watch details only in `watches`.
  Other tables store IDs and use JOINs to show names.
* **Calculated values are not stored.** Warranty status, stock status, delay level and
  technician workload are calculated when needed, so they can never become out of date.
* **History is kept.** `repair_updates` never changes old rows; it only adds new ones.
* **Prices are copied at the time of use** (`estimated_cost`, `unit_price_at_use`) so old
  records stay correct after a price change.
* **The database protects itself** with NOT NULL, UNIQUE, CHECK and FOREIGN KEY constraints,
  even if a bug in Python tried to save wrong data.

The design is in **Third Normal Form (3NF)** for practical purposes: every non-key column
depends only on its table's primary key. The copied prices are a deliberate exception to keep
historical bills accurate.

# Creating, Resetting and Backing Up the Database

| Task | Command |
|---|---|
| Create database, tables and demo data | `python init_db.py` |
| Delete everything and start again | `python init_db.py --reset` |
| Create tables without demo data | `python init_db.py --no-seed` |
| Same result using only MySQL | `mysql -u root -p < database/titan_watchcare_complete.sql` |
| Backup to a file | `mysqldump -u root -p titan_watchcare > backup.sql` |
| Restore a backup | `mysql -u root -p titan_watchcare < backup.sql` |

`init_db.py` reads `database/schema.sql`, splits it at every `;` and runs each
`CREATE TABLE IF NOT EXISTS` statement. Demo data from `database/seed_data.sql` is only inserted
when the `users` table is empty, so running it twice never creates duplicates. Demo dates use
`CURDATE() - INTERVAL n DAY`, so the sample repairs always look current.
