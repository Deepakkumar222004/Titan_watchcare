# Testing Plan

## Purpose

The aim of testing was to prove that every feature works with the **real MySQL database**,
that users can only do what their role allows, and that wrong input is rejected with a clear
message instead of crashing or saving bad data.

## Test levels

| Level | What is tested | Tool | Files |
|---|---|---|---|
| **1. Unit tests** | Pure Python logic with no database: hashing, validation, diagnosis rules, cost, warranty dates, status transitions, stock status, compatibility, delay rules | pytest | `tests/test_logic.py` (26 tests) |
| **2. Integration tests** | Python functions + real MySQL: registration, login, watches, requests, assignment, status workflow, access control, stock, warranty, prices, image upload | pytest | `tests/test_database.py` (23 tests) |
| **3. End-to-end (system) test** | The real app in a real browser, clicked through by a script, from registration to delivery for all three roles | Playwright + Chromium | `docs/tools/take_screenshots.py` (25 screenshots) |

The integration tests create a **separate database** called `titan_watchcare_test`, fill it
with the demo data, run the tests, and delete it at the end. The real database is never
touched.

## Test environment

| Item | Version |
|---|---|
| Operating system | Ubuntu 24.04 LTS |
| Python | 3.13.18 |
| MySQL Server | 8.0.46 |
| Streamlit | 1.68.0 |
| mysql-connector-python | 26.10.0 |
| pandas / Plotly / Pillow | 3.0.5 / 7.2.0 / 13.0.0 |
| pytest | 9.1.1 |
| Browser for E2E test | Chromium (Chrome for Testing 158) via Playwright 1.63 |
| Test date | 9 December 2026 |

## How to run the tests

```bash
# Unit + integration tests (MySQL must be running, .env must be correct)
python -m pytest tests -v

# End-to-end test (also produces the screenshots)
python init_db.py --reset          # start from fresh demo data
streamlit run app.py               # keep running in another terminal
python docs/tools/take_screenshots.py
```

# Test Cases and Results

**Status key:** *Pass* = the test was executed on the date above and the actual result matched
the expected result. The **Evidence** column names the automated test or screenshot that
proves it.

## Customer registration

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-01 | Register a new customer | Valid name, email, phone, password ×2 | Account created; success message | Account created; "Registration successful" shown | Pass | `test_register_and_login_customer`; screenshot 02 |
| TC-02 | Password stored securely | Look at `users.password_hash` | Starts with `pbkdf2_sha256$`; real password not visible | As expected | Pass | `test_password_is_stored_hashed` |
| TC-03 | Duplicate email | Register again with the same email | Rejected: "already exists" | Rejected with that message | Pass | `test_duplicate_email_rejected` |
| TC-04 | Invalid email / phone / weak password | `not-an-email`, `12345`, `short1` | Each rejected with a clear message | Rejected | Pass | `test_email_validation`, `test_phone_validation`, `test_password_rules` |

## Login and logout

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-05 | Valid demo logins | admin / technician / customer demo accounts | Each logs in; correct role; technician gets technician_id | As expected | Pass | `test_wrong_password_and_demo_logins`; E2E |
| TC-06 | Wrong password | admin email + `wrong-pass1` | Login refused | Refused ("Invalid email or password") | Pass | `test_wrong_password_and_demo_logins` |
| TC-07 | Deactivated account | Admin deactivates a customer, customer logs in | Refused: "deactivated" | Refused | Pass | `test_deactivated_user_cannot_login` |
| TC-08 | Logout | Click **Logout** | Session cleared; login page shown | Login page shown; next user logged in normally (done 5 times in E2E) | Pass | E2E script `logout()` |

## Role-based access

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-09 | Menu per role | Log in as each role | Customer: 6 pages; technician: 4; admin: 9; no other role's pages | As expected | Pass | Screenshots 08, 16, 25 (sidebars) |
| TC-10 | Customer cannot view another customer's request | `get_customer_request(request, other_customer)` | Nothing returned | `None` returned | Pass | `test_customer_cannot_view_other_customers_request` |
| TC-11 | Customer cannot edit another customer's watch | Rahul edits Anita's watch | No change in database | Brand still "Titan" | Pass | `test_customer_cannot_edit_other_customers_watch` |
| TC-12 | Customer cannot raise request for another's watch | Rahul + Anita's watch | Refused | Refused | Pass | `test_customer_cannot_request_for_other_watch` |
| TC-13 | Technician cannot update a request not assigned to them | Priya updates Ravi's request | Refused: "assigned to you" | Refused | Pass | `test_other_technician_cannot_update` |
| TC-14 | Technician cannot add parts to another's request | Ravi adds a part to Priya's request | Refused | Refused | Pass | `test_technician_cannot_add_parts_to_others_request` |
| TC-15 | Only admin creates technicians | Admin → Technicians → Add | User + technician rows created together (transaction) | Both rows created | Pass | `test_create_technician_uses_transaction` |

## Watch registration

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-16 | Add a watch | Titan / Edge Ceramic / KR-EDGE-2026 | Saved; appears in My Watches | Saved and listed | Pass | `test_add_watch_and_duplicate_serial`; screenshot 04 |
| TC-17 | Duplicate serial number | Same serial for another customer | Rejected: "already registered" | Rejected | Pass | `test_add_watch_and_duplicate_serial` |
| TC-18 | Invalid serial format | `AB`, `bad serial!` | Rejected | Rejected | Pass | `test_serial_number_rules` |

## Service request, image upload, diagnosis and cost

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-19 | Create a service request | Battery Problem for watch 1 | Row in service_requests (status Request Submitted, Battery Replacement, ₹500, expected date = today + 1) + 1 history row | As expected | Pass | `test_create_request_stores_diagnosis_and_history` |
| TC-20 | Request with photo through the UI | Broken Glass + PNG photo | Request #9 saved; photo saved in `uploads/`; path stored; photo visible to technician | As expected | Pass | Screenshots 05, 06, 17 |
| TC-21 | Valid image accepted and saved | 40×40 PNG | Accepted; saved as `uploads/req_<id>.png` | As expected | Pass | `test_image_upload_validation_and_saving` |
| TC-22 | Fake image rejected | Text file named `.png` | "not a valid image" | Rejected | Pass | `test_image_upload_validation_and_saving` |
| TC-23 | Wrong file type rejected | `.gif` | "Only JPG, JPEG and PNG" | Rejected | Pass | `test_image_upload_validation_and_saving` |
| TC-24 | Every issue type has a diagnosis rule | Compare `ISSUE_TYPES` with `DIAGNOSIS_RULES` | Same 7 items | Same | Pass | `test_every_issue_type_has_a_rule` |
| TC-25 | Diagnosis output | Battery Problem | Weak or dead battery → Battery Replacement, ₹500 | As expected | Pass | `test_battery_diagnosis_and_cost` |
| TC-26 | Diagnosis shown on screen | Broken Glass, no warranty | Possible problem, explanation, Glass Replacement, ₹1,200, "Not Registered", payable ₹1,200, disclaimer | As expected | Pass | Screenshot 05 |
| TC-27 | Warranty-covered fault | Watch Not Working + Active warranty | Covered; payable ₹0 | As expected | Pass | `test_warranty_covers_manufacturing_fault` |
| TC-28 | Expired warranty is charged | Watch Not Working + Expired | Not covered; payable ₹2,000 | As expected | Pass | `test_expired_warranty_is_charged`, `test_payable_amount` |
| TC-29 | Price change affects new estimates | Admin sets Glass Replacement to ₹1,350 | New diagnosis shows ₹1,350 | ₹1,350 | Pass | `test_price_change_updates_estimate` |

## Technician assignment and repair status

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-30 | Admin assigns technician | Assign Ravi to the new request | Status Assigned; technician name shown; history row added | As expected | Pass | `test_admin_assigns_technician`; screenshot 09 |
| TC-31 | Invalid transition refused | Assigned → Delivered | Refused | Refused | Pass | `test_invalid_transition_rejected`, `test_invalid_status_transitions` |
| TC-32 | Valid transitions allowed | e.g. Under Repair ↔ Waiting for Parts, Completed → Delivered | Allowed | Allowed | Pass | `test_valid_status_transitions` |
| TC-33 | Completion notes required | Under Repair → Completed without notes | Refused: "completion notes" | Refused | Pass | `test_technician_workflow_to_delivered` |
| TC-34 | Full workflow and history | Under Repair → (notes) → Completed → Delivered | Final status Delivered; `completed_at` set; history = Submitted, Assigned, Under Repair, Completed, Delivered | As expected | Pass | `test_technician_workflow_to_delivered`; screenshots 20, 22 |
| TC-35 | Customer sees the update after refresh | Customer clicks Refresh status | Tracker shows Delivered with 5 history entries | As expected | Pass | Screenshot 22 |

## Warranty eligibility

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-36 | Status by date | Expiry after / on / before today; no record | Active / Active / Expired / Not Registered | As expected | Pass | `test_warranty_status_by_date` |
| TC-37 | Days remaining | Expiry in 10 days; expired | 10; 0 | As expected | Pass | `test_warranty_days_remaining` |
| TC-38 | Date validation | Start before purchase; expiry = start | Both rejected | Rejected | Pass | `test_warranty_date_validation` |
| TC-39 | Admin creates warranty | Watch 8 (Not Registered) → save | Customer sees Active | Active | Pass | `test_warranty_create_and_status`; screenshot 10 |
| TC-40 | Customer warranty page | Anita: one active, one expired | Green "Eligible" and red "Not eligible" messages | As expected | Pass | Screenshot 24 |

## Spare parts inventory and low-stock alerts

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-41 | Recording a part reduces stock | 2 × Crown and Stem Set on Ravi's request | Stock reduced by 2; repair_parts row | As expected | Pass | `test_record_part_reduces_stock` |
| TC-42 | Stock never negative (recording) | 5 × Ceramic Bezel (stock 1) | Refused; stock unchanged (rollback) | As expected | Pass | `test_stock_never_goes_negative` |
| TC-43 | Stock never negative (admin adjust) | Remove more than available | Refused; stock unchanged | As expected | Pass | `test_stock_never_goes_negative` |
| TC-44 | Removing a recorded part returns stock | Remove the Crown and Stem line | Stock increased again | As expected | Pass | `test_remove_part_returns_stock` |
| TC-45 | Stock status | qty 0 / = min / > min | Out of Stock / Low Stock / In Stock | As expected | Pass | `test_stock_status` |
| TC-46 | Low-stock list | Demo data | SP-003, SP-006, SP-009, SP-011 listed | Listed | Pass | `test_low_stock_list_and_delete_protection`; screenshots 08, 12 |
| TC-47 | Used part cannot be deleted | Delete SP-001 (used in a repair) | Refused with explanation | Refused | Pass | `test_low_stock_list_and_delete_protection` |
| TC-48 | Compatibility | "Titan Edge" vs Titan Edge Ceramic / Titan Octane; "All Models" | Fits / does not fit / fits | As expected | Pass | `test_part_compatibility` |
| TC-49 | Part recorded through the UI | Priya records SP-003 on request #9 | Listed under parts; SP-003 stock 2 → 1 | As expected | Pass | Screenshot 19; database check |

## Delay warnings

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-50 | Finished repair | Delivered | Normal | Normal | Pass | `test_delay_finished_is_normal` |
| TC-51 | Past expected date | Under Repair, expected 2 days ago | Delayed, "2 day(s)" | As expected | Pass | `test_delay_past_expected_date` |
| TC-52 | Waiting for parts | Waiting for Parts | Potential Delay | As expected | Pass | `test_delay_waiting_for_parts` |
| TC-53 | Unassigned 2+ days | Request Submitted 2 days ago | Potential Delay | As expected | Pass | `test_delay_unassigned_for_two_days` |
| TC-54 | Technician overloaded | 5 active jobs, limit 5 | Potential Delay | As expected | Pass | `test_delay_technician_overloaded` |
| TC-55 | Due soon, not started | Assigned, due tomorrow | Potential Delay | As expected | Pass | `test_delay_due_soon_not_started` |
| TC-56 | On track | Under Repair, due in 6 days, 2/5 jobs | Normal | Normal | Pass | `test_delay_on_track` |
| TC-57 | Delay monitor page | Demo data | 1 Delayed, Potential Delay cases with reasons | As expected | Pass | Screenshot 11 |

## Database storage and retrieval

| ID | Test | Input / steps | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| TC-58 | Database created from scratch | `python init_db.py --reset` | 9 tables; demo data counts printed | As expected | Pass | Command output (User Manual, Step 8) |
| TC-59 | Complete SQL script works | Run `titan_watchcare_complete.sql` into an empty server | 9 users, 8 requests, 12 parts | As expected | Pass | Manual run |
| TC-60 | Dashboards read live data | New request #9 appears on admin dashboard and lists without restarting | Visible immediately on next page load | As expected | Pass | Screenshots 08, 09, 21 |
| TC-61 | All changes stored in MySQL | After E2E run, query tables for request #9 | 5 history rows, 1 repair_parts row, final cost 2100.00 | As expected | Pass | Database query (see Database Documentation, worked example) |
| TC-62 | No Python errors on any page | Open every page for every role | No exception boxes | None found | Pass | Smoke test of all 19 pages |

**Summary: 62 test cases, 62 passed, 0 failed.**

# Defects Found and Fixed

The end-to-end browser test found three real problems that the unit and integration tests could
not see. All three were fixed in the code and the tests were run again.

| # | Defect | Cause | Fix |
|---|---|---|---|
| D-1 | After a technician changed a request's status, the "Select request" dropdown jumped to a **different request**, so the next action (saving notes) went to the wrong request. | The dropdown labels included the status (e.g. "[Under Repair]"). When the status changed, the label changed, and Streamlit reset the dropdown to the first item. | Dropdown labels no longer contain values that change (status, quantity). Each dropdown also has a fixed `key`. Applied in all three dashboards. |
| D-2 | Green success messages disappeared immediately after actions such as "Assign technician". | The page re-runs (`st.rerun()`) to show fresh data, which clears the message. | New helper `show_result()` saves the message in `st.session_state`; `show_flash_message()` shows it once after the re-run. |
| D-3 | The status tracker showed *Waiting for Parts* as done for repairs that never waited for parts. | The tracker ticked every step before the current one. | `show_progress_tracker()` now checks the history; a skipped *Waiting for Parts* step shows a grey dash. |

# Automated Test Output

Output of `python -m pytest tests -v` (unchanged copy of the run):

```text
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.1.1, pluggy-1.6.0 -- /usr/local/bin/python3
rootdir: /home/claude/titan_watchcare
plugins: anyio-4.15.1, platformdirs-4.13.5
collecting ... collected 49 items

tests/test_database.py::test_register_and_login_customer PASSED          [  2%]
tests/test_database.py::test_password_is_stored_hashed PASSED            [  4%]
tests/test_database.py::test_duplicate_email_rejected PASSED             [  6%]
tests/test_database.py::test_wrong_password_and_demo_logins PASSED       [  8%]
tests/test_database.py::test_deactivated_user_cannot_login PASSED        [ 10%]
tests/test_database.py::test_create_technician_uses_transaction PASSED   [ 12%]
tests/test_database.py::test_add_watch_and_duplicate_serial PASSED       [ 14%]
tests/test_database.py::test_customer_cannot_edit_other_customers_watch PASSED [ 16%]
tests/test_database.py::test_create_request_stores_diagnosis_and_history PASSED [ 18%]
tests/test_database.py::test_customer_cannot_request_for_other_watch PASSED [ 20%]
tests/test_database.py::test_customer_cannot_view_other_customers_request PASSED [ 22%]
tests/test_database.py::test_admin_assigns_technician PASSED             [ 24%]
tests/test_database.py::test_other_technician_cannot_update PASSED       [ 26%]
tests/test_database.py::test_invalid_transition_rejected PASSED          [ 28%]
tests/test_database.py::test_technician_workflow_to_delivered PASSED     [ 30%]
tests/test_database.py::test_record_part_reduces_stock PASSED            [ 32%]
tests/test_database.py::test_stock_never_goes_negative PASSED            [ 34%]
tests/test_database.py::test_technician_cannot_add_parts_to_others_request PASSED [ 36%]
tests/test_database.py::test_remove_part_returns_stock PASSED            [ 38%]
tests/test_database.py::test_low_stock_list_and_delete_protection PASSED [ 40%]
tests/test_database.py::test_warranty_create_and_status PASSED           [ 42%]
tests/test_database.py::test_price_change_updates_estimate PASSED        [ 44%]
tests/test_database.py::test_image_upload_validation_and_saving PASSED   [ 46%]
tests/test_logic.py::test_password_hash_is_not_plain_text PASSED         [ 48%]
tests/test_logic.py::test_verify_correct_and_wrong_password PASSED       [ 51%]
tests/test_logic.py::test_same_password_gets_different_salt PASSED       [ 53%]
tests/test_logic.py::test_email_validation PASSED                        [ 55%]
tests/test_logic.py::test_phone_validation PASSED                        [ 57%]
tests/test_logic.py::test_password_rules PASSED                          [ 59%]
tests/test_logic.py::test_serial_number_rules PASSED                     [ 61%]
tests/test_logic.py::test_every_issue_type_has_a_rule PASSED             [ 63%]
tests/test_logic.py::test_battery_diagnosis_and_cost PASSED              [ 65%]
tests/test_logic.py::test_warranty_covers_manufacturing_fault PASSED     [ 67%]
tests/test_logic.py::test_expired_warranty_is_charged PASSED             [ 69%]
tests/test_logic.py::test_payable_amount PASSED                          [ 71%]
tests/test_logic.py::test_warranty_status_by_date PASSED                 [ 73%]
tests/test_logic.py::test_warranty_days_remaining PASSED                 [ 75%]
tests/test_logic.py::test_warranty_date_validation PASSED                [ 77%]
tests/test_logic.py::test_valid_status_transitions PASSED                [ 79%]
tests/test_logic.py::test_invalid_status_transitions PASSED              [ 81%]
tests/test_logic.py::test_stock_status PASSED                            [ 83%]
tests/test_logic.py::test_part_compatibility PASSED                      [ 85%]
tests/test_logic.py::test_delay_finished_is_normal PASSED                [ 87%]
tests/test_logic.py::test_delay_past_expected_date PASSED                [ 89%]
tests/test_logic.py::test_delay_waiting_for_parts PASSED                 [ 91%]
tests/test_logic.py::test_delay_unassigned_for_two_days PASSED           [ 93%]
tests/test_logic.py::test_delay_technician_overloaded PASSED             [ 95%]
tests/test_logic.py::test_delay_due_soon_not_started PASSED              [ 97%]
tests/test_logic.py::test_delay_on_track PASSED                          [100%]

============================== 49 passed in 1.41s ==============================
```

# Conclusion

All 49 automated tests and all 62 documented test cases passed, and a complete repair was
carried out through the real user interface for all three roles. The application stores every
change in MySQL, enforces role-based access in the queries themselves, rejects invalid input,
keeps stock from going negative and reports delays according to the documented rules.

**Limitations of testing:** tests were run on one computer with one MySQL server and a single
user at a time per role; heavy simultaneous use by many users and different operating systems
were not tested. Row locks (`SELECT ... FOR UPDATE`) are used to protect stock and status
changes when two users act at the same moment.
