-- =====================================================================
-- TITAN WATCHCARE - COMPLETE SQL SCRIPT (SQLite 3 schema + demo data)
-- File: database/titan_watchcare_complete.sql
--
-- Use this with the sqlite3 CLI instead of "python init_db.py" if desired:
--
--   sqlite3 watchcare.db < database/titan_watchcare_complete.sql
--
-- WARNING: this script DROPS all tables first.
-- It is schema.sql + seed_data.sql joined together. If you change
-- either file, update this one as well.
-- =====================================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS repair_parts;
DROP TABLE IF EXISTS spare_parts;
DROP TABLE IF EXISTS repair_updates;
DROP TABLE IF EXISTS service_requests;
DROP TABLE IF EXISTS repair_costs;
DROP TABLE IF EXISTS warranties;
DROP TABLE IF EXISTS watches;
DROP TABLE IF EXISTS technicians;
DROP TABLE IF EXISTS users;

PRAGMA foreign_keys = ON;

-- =====================================================================
-- TITAN WATCHCARE - Database Schema (SQLite 3)
-- =====================================================================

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

-- =====================================================================
-- Synthetic DEMO data
-- =====================================================================

INSERT INTO users (user_id, full_name, email, phone, password_hash, role, created_at) VALUES
(1, 'System Admin', 'admin@watchcare.demo', '9800000001',
 'pbkdf2_sha256$100000$3a28ac2bec8a649c34253b9aa3d618ab$004eecc095c7d0cc484887a439098105edb120ad0690ad639123cb10dc2a5adc', 'admin', DATETIME('now', 'localtime', '-60 days')),
(2, 'Ravi Kumar', 'ravi.tech@watchcare.demo', '9800000002',
 'pbkdf2_sha256$100000$9f44dddbf4256f0da924343a5d9be636$e30f3a91b1be0c8a1ffdf1865940654717545a5d1d75437f45a43e7fb331ed4c', 'technician', DATETIME('now', 'localtime', '-60 days')),
(3, 'Priya Sharma', 'priya.tech@watchcare.demo', '9800000003',
 'pbkdf2_sha256$100000$4b636a00d2e7aeb54a9a4c1d1fef85e0$6a2e235a8cf124490ae946f706aa94b4f80fe092372aaa44b642bbe684d2be8c', 'technician', DATETIME('now', 'localtime', '-60 days')),
(4, 'Arjun Mehta', 'arjun.tech@watchcare.demo', '9800000004',
 'pbkdf2_sha256$100000$2bbf93a3cdc2cbd452a53f5fbb2fa05d$20c241dddda8a7557dc055a040dffab8d0316881bf32f110914fe26488469859', 'technician', DATETIME('now', 'localtime', '-60 days')),
(5, 'Anita Rao', 'anita.customer@watchcare.demo', '9876500001',
 'pbkdf2_sha256$100000$e263c101ac16e572a6ebcc4499ef29a6$1c8360b1899258465bfafa577a65f89aa591633529953f49d85a3d49b24e2f64', 'customer', DATETIME('now', 'localtime', '-60 days')),
(6, 'Rahul Verma', 'rahul.customer@watchcare.demo', '9876500002',
 'pbkdf2_sha256$100000$88f1c1664ab518af2158df44f44f166e$2a37fe030c184300c9ff156227397fb0f3235d43b73ae49deaecb9f21f817597', 'customer', DATETIME('now', 'localtime', '-60 days')),
(7, 'Meera Iyer', 'meera.customer@watchcare.demo', '9876500003',
 'pbkdf2_sha256$100000$00a163c76127e12c657c7e4a365dfd6f$57171d21bd507b58f6e575bf818849507610ff9ad6e7c6dcedc0326e4c85e9ff', 'customer', DATETIME('now', 'localtime', '-60 days')),
(8, 'Vikram Singh', 'vikram.customer@watchcare.demo', '9876500004',
 'pbkdf2_sha256$100000$e2ae376fd0bc3200913db205d728ed7f$47df02be0993ca0544eb15f93eecbb092d7838136510ad2269a5d91e94cf186d', 'customer', DATETIME('now', 'localtime', '-60 days')),
(9, 'Sneha Patel', 'sneha.customer@watchcare.demo', '9876500005',
 'pbkdf2_sha256$100000$a5ceebcce10f17ed9ac324f20a890a84$9c6aea64431cea69443c26f636524466e8cb915c30ad02396bc5a0a2d370a420', 'customer', DATETIME('now', 'localtime', '-60 days'));

INSERT INTO technicians (technician_id, user_id, specialization, experience_years, max_active_jobs, is_available) VALUES
(1, 2, 'Movement & Battery', 8, 5, 1),
(2, 3, 'Glass & Strap', 5, 5, 1),
(3, 4, 'Water Damage & General Servicing', 3, 4, 1);

INSERT INTO watches (watch_id, customer_id, brand, model, serial_number, purchase_date) VALUES
(1, 5, 'Titan',    'Edge Ceramic',      'DEMO-TE-1001', DATE('now', 'localtime', '-200 days')),
(2, 5, 'Fastrack', 'Reflex Play',       'DEMO-FR-1002', DATE('now', 'localtime', '-800 days')),
(3, 6, 'Titan',    'Raga Viva',         'DEMO-TR-1003', DATE('now', 'localtime', '-400 days')),
(4, 6, 'Sonata',   'Superfibre',        'DEMO-SS-1004', DATE('now', 'localtime', '-60 days')),
(5, 7, 'Titan',    'Octane',            'DEMO-TO-1005', DATE('now', 'localtime', '-1000 days')),
(6, 8, 'Casio',    'Vintage A168',      'DEMO-CV-1006', DATE('now', 'localtime', '-150 days')),
(7, 9, 'Titan',    'Neo Splash',        'DEMO-TN-1007', DATE('now', 'localtime', '-30 days')),
(8, 7, 'Fossil',   'Grant Chronograph', 'DEMO-FG-1008', DATE('now', 'localtime', '-500 days'));

INSERT INTO warranties (watch_id, warranty_start_date, warranty_expiry_date, purchase_store, invoice_number, purchase_price, notes) VALUES
(1, DATE('now', 'localtime', '-200 days'),  DATE('now', 'localtime', '-200 days', '+2 years'),  'Demo World of Titan, Chennai',   'DEMO-INV-5001', 18995.00, '2-year manufacturer warranty'),
(2, DATE('now', 'localtime', '-800 days'),  DATE('now', 'localtime', '-800 days', '+1 year'),   'Demo Fastrack Store, Bengaluru', 'DEMO-INV-5002', 2495.00,  '1-year warranty'),
(3, DATE('now', 'localtime', '-400 days'),  DATE('now', 'localtime', '-400 days', '+2 years'),  'Demo Helios Store, Coimbatore',  'DEMO-INV-5003', 8750.00,  NULL),
(4, DATE('now', 'localtime', '-60 days'),   DATE('now', 'localtime', '-60 days', '+1 year'),    'Demo Online Store',              'DEMO-INV-5004', 1295.00,  NULL),
(5, DATE('now', 'localtime', '-1000 days'), DATE('now', 'localtime', '-1000 days', '+2 years'), 'Demo World of Titan, Madurai',   'DEMO-INV-5005', 11495.00, NULL),
(6, DATE('now', 'localtime', '-150 days'),  DATE('now', 'localtime', '-150 days', '+1 year'),   'Demo Watch Gallery, Mumbai',     'DEMO-INV-5006', 1995.00,  NULL),
(7, DATE('now', 'localtime', '-30 days'),   DATE('now', 'localtime', '-30 days', '+2 years'),   'Demo World of Titan, Pune',      'DEMO-INV-5007', 6495.00,  'Gift purchase');

INSERT INTO repair_costs (cost_id, service_name, base_cost, estimated_days, description) VALUES
(1, 'Battery Replacement',  500.00,  1, 'Replace the battery and test the watch'),
(2, 'Strap Replacement',    800.00,  2, 'Replace damaged strap or bracelet'),
(3, 'Glass Replacement',    1200.00, 3, 'Replace cracked or broken glass'),
(4, 'Movement Repair',      2000.00, 7, 'Clean, adjust or repair the movement'),
(5, 'Water Damage Service', 1500.00, 5, 'Open, dry, clean and reseal the watch'),
(6, 'General Inspection',   300.00,  2, 'Inspection for problems that do not fit a category');

INSERT INTO spare_parts (part_id, part_code, part_name, compatible_model, quantity_available, minimum_stock_level, unit_price) VALUES
(1,  'SP-001', 'Battery SR626SW',            'All Models',      40, 10, 150.00),
(2,  'SP-002', 'Battery CR2025',             'Titan Edge',      6,  5,  180.00),
(3,  'SP-003', 'Sapphire Glass 38mm',        'Titan Edge',      2,  3,  900.00),
(4,  'SP-004', 'Mineral Glass 40mm',         'All Models',      12, 5,  450.00),
(5,  'SP-005', 'Leather Strap 20mm Brown',   'All Models',      15, 5,  400.00),
(6,  'SP-006', 'Silicone Strap 22mm Black',  'Fastrack Reflex', 0,  4,  350.00),
(7,  'SP-007', 'Steel Bracelet 18mm',        'Titan Raga',      4,  3,  1100.00),
(8,  'SP-008', 'Quartz Movement Miyota 2035','All Models',      5,  3,  1400.00),
(9,  'SP-009', 'Gasket Seal Kit',            'All Models',      3,  5,  200.00),
(10, 'SP-010', 'Crown and Stem Set',         'Titan Octane',    7,  3,  500.00),
(11, 'SP-011', 'Ceramic Bezel',              'Titan Edge',      1,  2,  1600.00),
(12, 'SP-012', 'Buckle Clasp 20mm',          'All Models',      20, 5,  120.00);

INSERT INTO service_requests (request_id, watch_id, technician_id, issue_type, issue_description, image_path,
    possible_problem, recommended_service, estimated_cost, final_cost, warranty_covered, status,
    diagnosis_notes, completion_notes, expected_completion_date, created_at, completed_at) VALUES
(1, 5, 1, 'Watch Not Working', 'Watch stopped suddenly last week.', NULL,
    'Movement fault or completely drained battery', 'Movement Repair', 2000.00, NULL, 0, 'Under Repair',
    'Battery is fine. Crown stem is broken and the movement needs cleaning.', NULL,
    DATE('now', 'localtime', '-1 day'), DATETIME('now', 'localtime', '-6 days'), NULL),
(2, 1, 2, 'Broken Glass', 'Glass cracked after a fall.', NULL,
    'Cracked or shattered watch glass (crystal)', 'Glass Replacement', 1200.00, NULL, 0, 'Waiting for Parts',
    'Sapphire glass needed. Current stock is below the minimum level, reorder placed.', NULL,
    DATE('now', 'localtime', '+1 day'), DATETIME('now', 'localtime', '-3 days'), NULL),
(3, 3, 1, 'Battery Problem', 'Second hand jumps every few seconds.', NULL,
    'Weak or dead battery', 'Battery Replacement', 500.00, 650.00, 0, 'Completed',
    'Battery voltage low.', 'Replaced battery SR626SW and tested for 24 hours.',
    DATE('now', 'localtime', '-9 days'), DATETIME('now', 'localtime', '-10 days'), DATETIME('now', 'localtime', '-9 days')),
(4, 2, 2, 'Strap Damage', 'Strap torn near the buckle.', NULL,
    'Torn, worn or broken strap / bracelet', 'Strap Replacement', 800.00, 1200.00, 0, 'Delivered',
    'Original silicone strap out of stock, customer agreed to leather strap.', 'Fitted a 20mm brown leather strap.',
    DATE('now', 'localtime', '-18 days'), DATETIME('now', 'localtime', '-20 days'), DATETIME('now', 'localtime', '-17 days')),
(5, 6, 1, 'Time Accuracy Problem', 'Watch loses about 2 minutes every day.', NULL,
    'Movement needs regulation or servicing', 'Movement Repair', 2000.00, NULL, 1, 'Assigned',
    NULL, NULL,
    DATE('now', 'localtime', '+6 days'), DATETIME('now', 'localtime', '-1 day'), NULL),
(6, 7, NULL, 'Water Damage', 'Fog visible under the glass after swimming.', NULL,
    'Moisture inside the watch case', 'Water Damage Service', 1500.00, NULL, 0, 'Request Submitted',
    NULL, NULL,
    DATE('now', 'localtime', '+2 days'), DATETIME('now', 'localtime', '-3 days'), NULL),
(7, 4, NULL, 'Battery Problem', 'Watch stopped this morning.', NULL,
    'Weak or dead battery', 'Battery Replacement', 500.00, NULL, 0, 'Request Submitted',
    NULL, NULL,
    DATE('now', 'localtime', '+1 day'), DATETIME('now', 'localtime', '-2 hours'), NULL),
(8, 8, 3, 'Other', 'Chronograph pusher feels stuck.', NULL,
    'Needs physical inspection', 'General Inspection', 300.00, NULL, 0, 'Under Repair',
    'Pusher gasket is swollen. Cleaning and lubrication in progress.', NULL,
    DATE('now', 'localtime', '+1 day'), DATETIME('now', 'localtime', '-2 days'), NULL);

INSERT INTO repair_updates (request_id, old_status, new_status, note, updated_by, updated_at) VALUES
(1, NULL, 'Request Submitted', 'Request created by customer', 7, DATETIME('now', 'localtime', '-6 days')),
(1, 'Request Submitted', 'Assigned', 'Assigned to Ravi Kumar', 1, DATETIME('now', 'localtime', '-6 days', '+2 hours')),
(1, 'Assigned', 'Under Repair', 'Movement opened for inspection', 2, DATETIME('now', 'localtime', '-5 days')),
(2, NULL, 'Request Submitted', 'Request created by customer', 5, DATETIME('now', 'localtime', '-3 days')),
(2, 'Request Submitted', 'Assigned', 'Assigned to Priya Sharma', 1, DATETIME('now', 'localtime', '-3 days', '+1 hour')),
(2, 'Assigned', 'Under Repair', NULL, 3, DATETIME('now', 'localtime', '-2 days')),
(2, 'Under Repair', 'Waiting for Parts', 'Sapphire glass ordered', 3, DATETIME('now', 'localtime', '-2 days', '+3 hours')),
(3, NULL, 'Request Submitted', 'Request created by customer', 6, DATETIME('now', 'localtime', '-10 days')),
(3, 'Request Submitted', 'Assigned', 'Assigned to Ravi Kumar', 1, DATETIME('now', 'localtime', '-10 days', '+1 hour')),
(3, 'Assigned', 'Under Repair', NULL, 2, DATETIME('now', 'localtime', '-10 days', '+3 hours')),
(3, 'Under Repair', 'Completed', 'Battery replaced', 2, DATETIME('now', 'localtime', '-9 days')),
(4, NULL, 'Request Submitted', 'Request created by customer', 5, DATETIME('now', 'localtime', '-20 days')),
(4, 'Request Submitted', 'Assigned', 'Assigned to Priya Sharma', 1, DATETIME('now', 'localtime', '-20 days', '+2 hours')),
(4, 'Assigned', 'Under Repair', NULL, 3, DATETIME('now', 'localtime', '-19 days')),
(4, 'Under Repair', 'Completed', 'New strap fitted', 3, DATETIME('now', 'localtime', '-17 days')),
(4, 'Completed', 'Delivered', 'Handed over to customer', 1, DATETIME('now', 'localtime', '-16 days')),
(5, NULL, 'Request Submitted', 'Request created by customer', 8, DATETIME('now', 'localtime', '-1 day')),
(5, 'Request Submitted', 'Assigned', 'Assigned to Ravi Kumar', 1, DATETIME('now', 'localtime', '-1 day', '+1 hour')),
(6, NULL, 'Request Submitted', 'Request created by customer', 9, DATETIME('now', 'localtime', '-3 days')),
(7, NULL, 'Request Submitted', 'Request created by customer', 6, DATETIME('now', 'localtime', '-2 hours')),
(8, NULL, 'Request Submitted', 'Request created by customer', 7, DATETIME('now', 'localtime', '-2 days')),
(8, 'Request Submitted', 'Assigned', 'Assigned to Arjun Mehta', 1, DATETIME('now', 'localtime', '-2 days', '+1 hour')),
(8, 'Assigned', 'Under Repair', NULL, 4, DATETIME('now', 'localtime', '-1 day'));

INSERT INTO repair_parts (request_id, part_id, quantity_used, unit_price_at_use, added_by, added_at) VALUES
(3, 1,  1, 150.00, 2, DATETIME('now', 'localtime', '-9 days')),
(4, 5,  1, 400.00, 3, DATETIME('now', 'localtime', '-17 days')),
(1, 10, 1, 500.00, 2, DATETIME('now', 'localtime', '-4 days'));
