-- =====================================================================
-- TITAN WATCHCARE - Database Schema (SQLite 3)
-- File: database/schema.sql
--
-- This file creates all 9 tables used by the application.
-- It is read and executed automatically on startup (and by init_db.py).
-- Every table uses "IF NOT EXISTS", so running it again is safe.
--
-- Independent student project. Not an official Titan Company product.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. users : every person who can log in (customer, technician, admin)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name      TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,
    phone          TEXT NOT NULL,
    password_hash  TEXT NOT NULL,
    role           TEXT NOT NULL CHECK (role IN ('customer', 'technician', 'admin')),
    is_active      INTEGER NOT NULL DEFAULT 1,
    created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- 2. technicians : extra details for users whose role is 'technician'
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS technicians (
    technician_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL UNIQUE,
    specialization    TEXT NOT NULL,
    experience_years  INTEGER NOT NULL DEFAULT 0,
    max_active_jobs   INTEGER NOT NULL DEFAULT 5,
    is_available      INTEGER NOT NULL DEFAULT 1,
    CONSTRAINT fk_technician_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT chk_experience CHECK (experience_years >= 0),
    CONSTRAINT chk_max_jobs   CHECK (max_active_jobs > 0)
);

-- ---------------------------------------------------------------------
-- 3. watches : watches registered by customers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS watches (
    watch_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER NOT NULL,
    brand          TEXT NOT NULL,
    model          TEXT NOT NULL,
    serial_number  TEXT NOT NULL UNIQUE,
    purchase_date  DATE NOT NULL,
    created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_watch_customer FOREIGN KEY (customer_id)
        REFERENCES users(user_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- 4. warranties : one warranty record per watch (entered by admin)
--    Warranty status (Active / Expired) is NOT stored. It is calculated
--    from warranty_expiry_date and today's date in modules/warranty.py
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS warranties (
    warranty_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    watch_id              INTEGER NOT NULL UNIQUE,
    warranty_start_date   DATE NOT NULL,
    warranty_expiry_date  DATE NOT NULL,
    purchase_store        TEXT NOT NULL,
    invoice_number        TEXT NOT NULL,
    purchase_price        REAL NOT NULL DEFAULT 0.00,
    notes                 TEXT NULL,
    updated_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_warranty_watch FOREIGN KEY (watch_id)
        REFERENCES watches(watch_id) ON DELETE CASCADE,
    CONSTRAINT chk_warranty_dates CHECK (warranty_expiry_date >= warranty_start_date),
    CONSTRAINT chk_purchase_price CHECK (purchase_price >= 0)
);

-- ---------------------------------------------------------------------
-- 5. repair_costs : price list managed by admin
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repair_costs (
    cost_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name    TEXT NOT NULL UNIQUE,
    base_cost       REAL NOT NULL,
    estimated_days  INTEGER NOT NULL DEFAULT 3,
    description     TEXT NULL,
    updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_base_cost CHECK (base_cost >= 0),
    CONSTRAINT chk_estimated_days CHECK (estimated_days > 0)
);

-- ---------------------------------------------------------------------
-- 6. service_requests : repair requests raised by customers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS service_requests (
    request_id                INTEGER PRIMARY KEY AUTOINCREMENT,
    watch_id                  INTEGER NOT NULL,
    technician_id             INTEGER NULL,
    issue_type                TEXT NOT NULL CHECK (issue_type IN (
                                  'Battery Problem', 'Watch Not Working',
                                  'Broken Glass', 'Strap Damage',
                                  'Time Accuracy Problem', 'Water Damage',
                                  'Other'
                              )),
    issue_description         TEXT NULL,
    image_path                TEXT NULL,
    possible_problem          TEXT NOT NULL,
    recommended_service       TEXT NOT NULL,
    estimated_cost            REAL NOT NULL,
    final_cost                REAL NULL,
    warranty_covered          INTEGER NOT NULL DEFAULT 0,
    status                    TEXT NOT NULL DEFAULT 'Request Submitted'
                              CHECK (status IN (
                                  'Request Submitted', 'Assigned', 'Under Repair',
                                  'Waiting for Parts', 'Completed', 'Delivered'
                              )),
    diagnosis_notes           TEXT NULL,
    completion_notes          TEXT NULL,
    expected_completion_date  DATE NULL,
    created_at                DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at                DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at              DATETIME NULL,
    CONSTRAINT fk_request_watch FOREIGN KEY (watch_id)
        REFERENCES watches(watch_id) ON DELETE CASCADE,
    CONSTRAINT fk_request_technician FOREIGN KEY (technician_id)
        REFERENCES technicians(technician_id) ON DELETE SET NULL,
    CONSTRAINT chk_estimated_cost CHECK (estimated_cost >= 0),
    CONSTRAINT chk_final_cost CHECK (final_cost IS NULL OR final_cost >= 0)
);

-- ---------------------------------------------------------------------
-- 7. repair_updates : history of every status change (timeline)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repair_updates (
    update_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id   INTEGER NOT NULL,
    old_status   TEXT NULL,
    new_status   TEXT NOT NULL,
    note         TEXT NULL,
    updated_by   INTEGER NOT NULL,
    updated_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_update_request FOREIGN KEY (request_id)
        REFERENCES service_requests(request_id) ON DELETE CASCADE,
    CONSTRAINT fk_update_user FOREIGN KEY (updated_by)
        REFERENCES users(user_id)
);

-- ---------------------------------------------------------------------
-- 8. spare_parts : inventory of spare parts
--    Stock status (In Stock / Low Stock / Out of Stock) is calculated
--    in modules/spare_parts.py from quantity and minimum level.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS spare_parts (
    part_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    part_code            TEXT NOT NULL UNIQUE,
    part_name            TEXT NOT NULL,
    compatible_model     TEXT NOT NULL,
    quantity_available   INTEGER NOT NULL DEFAULT 0,
    minimum_stock_level  INTEGER NOT NULL DEFAULT 5,
    unit_price           REAL NOT NULL,
    CONSTRAINT chk_quantity  CHECK (quantity_available >= 0),
    CONSTRAINT chk_min_stock CHECK (minimum_stock_level >= 0),
    CONSTRAINT chk_unit_price CHECK (unit_price >= 0)
);

-- ---------------------------------------------------------------------
-- 9. repair_parts : which spare parts were used in which repair
--    (many-to-many link between service_requests and spare_parts)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repair_parts (
    repair_part_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id         INTEGER NOT NULL,
    part_id            INTEGER NOT NULL,
    quantity_used      INTEGER NOT NULL,
    unit_price_at_use  REAL NOT NULL,
    added_by           INTEGER NOT NULL,
    added_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_request_part UNIQUE (request_id, part_id),
    CONSTRAINT fk_rp_request FOREIGN KEY (request_id)
        REFERENCES service_requests(request_id) ON DELETE CASCADE,
    CONSTRAINT fk_rp_part FOREIGN KEY (part_id)
        REFERENCES spare_parts(part_id),
    CONSTRAINT fk_rp_user FOREIGN KEY (added_by)
        REFERENCES users(user_id),
    CONSTRAINT chk_quantity_used CHECK (quantity_used > 0)
);
