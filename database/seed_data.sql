-- =====================================================================
-- TITAN WATCHCARE - Synthetic DEMO data (SQLite 3)
-- File: database/seed_data.sql
--
-- All people, watches, serial numbers and invoices below are made up
-- for demonstration. Demo logins end with @watchcare.demo and serial
-- numbers start with DEMO-.
--
-- Dates use DATE('now', ...) / DATETIME('now', ...), so the demo always
-- looks "current" on the day the database is initialised (some repairs
-- will show as Delayed or Potential Delay on purpose).
--
-- Demo passwords:  admin = Admin@123   technicians = Tech@123
--                  customers = Customer@123
-- Only the PBKDF2 hashes are stored, never the plain passwords.
--
-- init_db.py runs this file only when the users table is empty.
-- =====================================================================

-- ---------------------------- users ---------------------------------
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

-- ---------------------------- technicians ---------------------------
INSERT INTO technicians (technician_id, user_id, specialization, experience_years, max_active_jobs, is_available) VALUES
(1, 2, 'Movement & Battery', 8, 5, 1),
(2, 3, 'Glass & Strap', 5, 5, 1),
(3, 4, 'Water Damage & General Servicing', 3, 4, 1);

-- ---------------------------- watches -------------------------------
INSERT INTO watches (watch_id, customer_id, brand, model, serial_number, purchase_date) VALUES
(1, 5, 'Titan',    'Edge Ceramic',      'DEMO-TE-1001', DATE('now', 'localtime', '-200 days')),
(2, 5, 'Fastrack', 'Reflex Play',       'DEMO-FR-1002', DATE('now', 'localtime', '-800 days')),
(3, 6, 'Titan',    'Raga Viva',         'DEMO-TR-1003', DATE('now', 'localtime', '-400 days')),
(4, 6, 'Sonata',   'Superfibre',        'DEMO-SS-1004', DATE('now', 'localtime', '-60 days')),
(5, 7, 'Titan',    'Octane',            'DEMO-TO-1005', DATE('now', 'localtime', '-1000 days')),
(6, 8, 'Casio',    'Vintage A168',      'DEMO-CV-1006', DATE('now', 'localtime', '-150 days')),
(7, 9, 'Titan',    'Neo Splash',        'DEMO-TN-1007', DATE('now', 'localtime', '-30 days')),
(8, 7, 'Fossil',   'Grant Chronograph', 'DEMO-FG-1008', DATE('now', 'localtime', '-500 days'));

-- ---------------------------- warranties ----------------------------
-- Watch 8 has no warranty on purpose (shows "Not Registered").
INSERT INTO warranties (watch_id, warranty_start_date, warranty_expiry_date, purchase_store, invoice_number, purchase_price, notes) VALUES
(1, DATE('now', 'localtime', '-200 days'),  DATE('now', 'localtime', '-200 days', '+2 years'),  'Demo World of Titan, Chennai',   'DEMO-INV-5001', 18995.00, '2-year manufacturer warranty'),
(2, DATE('now', 'localtime', '-800 days'),  DATE('now', 'localtime', '-800 days', '+1 year'),   'Demo Fastrack Store, Bengaluru', 'DEMO-INV-5002', 2495.00,  '1-year warranty'),
(3, DATE('now', 'localtime', '-400 days'),  DATE('now', 'localtime', '-400 days', '+2 years'),  'Demo Helios Store, Coimbatore',  'DEMO-INV-5003', 8750.00,  NULL),
(4, DATE('now', 'localtime', '-60 days'),   DATE('now', 'localtime', '-60 days', '+1 year'),    'Demo Online Store',              'DEMO-INV-5004', 1295.00,  NULL),
(5, DATE('now', 'localtime', '-1000 days'), DATE('now', 'localtime', '-1000 days', '+2 years'), 'Demo World of Titan, Madurai',   'DEMO-INV-5005', 11495.00, NULL),
(6, DATE('now', 'localtime', '-150 days'),  DATE('now', 'localtime', '-150 days', '+1 year'),   'Demo Watch Gallery, Mumbai',     'DEMO-INV-5006', 1995.00,  NULL),
(7, DATE('now', 'localtime', '-30 days'),   DATE('now', 'localtime', '-30 days', '+2 years'),   'Demo World of Titan, Pune',      'DEMO-INV-5007', 6495.00,  'Gift purchase');

-- ---------------------------- repair_costs --------------------------
INSERT INTO repair_costs (cost_id, service_name, base_cost, estimated_days, description) VALUES
(1, 'Battery Replacement',  500.00,  1, 'Replace the battery and test the watch'),
(2, 'Strap Replacement',    800.00,  2, 'Replace damaged strap or bracelet'),
(3, 'Glass Replacement',    1200.00, 3, 'Replace cracked or broken glass'),
(4, 'Movement Repair',      2000.00, 7, 'Clean, adjust or repair the movement'),
(5, 'Water Damage Service', 1500.00, 5, 'Open, dry, clean and reseal the watch'),
(6, 'General Inspection',   300.00,  2, 'Inspection for problems that do not fit a category');

-- ---------------------------- spare_parts ---------------------------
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

-- ---------------------------- service_requests ----------------------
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

-- ---------------------------- repair_updates ------------------------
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

-- ---------------------------- repair_parts --------------------------
-- (stock numbers above are the amounts LEFT after these parts were used)
INSERT INTO repair_parts (request_id, part_id, quantity_used, unit_price_at_use, added_by, added_at) VALUES
(3, 1,  1, 150.00, 2, DATETIME('now', 'localtime', '-9 days')),
(4, 5,  1, 400.00, 3, DATETIME('now', 'localtime', '-17 days')),
(1, 10, 1, 500.00, 2, DATETIME('now', 'localtime', '-4 days'));
