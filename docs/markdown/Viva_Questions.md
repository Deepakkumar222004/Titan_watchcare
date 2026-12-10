# How to Use This Guide

These questions are the kind examiners usually ask in a project viva. The answers are written
in simple English and refer to the **actual code** of TITAN WATCHCARE, so you can open the file
and show the examiner. Practise explaining each answer in your own words – do not memorise
them word for word.

**Tip:** for any answer, being able to say *"It is in this file, in this function"* and open it
makes a very good impression.

# Project Overview

**Q1. What is your project about?**
TITAN WATCHCARE is a web application for managing watch servicing. Customers register watches,
raise repair requests, see a preliminary diagnosis and estimated cost, check warranty and track
repairs. Technicians update repairs and record spare parts. The admin assigns work and manages
prices, inventory, warranties and accounts. It is built with Python, Streamlit and MySQL.

**Q2. What problem does it solve?**
Watch owners cannot easily see repair status, costs or warranty validity, and service centres
lose track of requests, technician workload, spare parts and delays when they use paper or
spreadsheets. Our system keeps all of this in one database and shows each person what they
need.

**Q3. Who are the users and what can each do?**
Three roles: **customer** (watches, requests, tracking, warranty, history), **technician**
(assigned requests, notes, status, spare parts) and **admin** (everything: dashboard,
assignment, costs, inventory, warranties, customers, technicians, delays, reports).

**Q4. Is this an official Titan product?**
No. It is an independent student project for learning. It does not connect to any Titan
system, and the app shows this disclaimer on the login page and in the sidebar.

**Q5. Why is it called "AI-based" diagnosis if you did not use machine learning?**
It is a **rule-based expert system**, which is one of the simplest forms of AI: knowledge is
written as rules ("if the issue is Broken Glass, the likely problem is cracked glass and the
service is Glass Replacement"). We clearly say it is rule-based and preliminary. We did **not**
claim image recognition – the photo is only stored for the technician.

# Python

**Q6. Why did you choose Python?**
Python is easy to read, has a huge standard library (we used `hashlib`, `datetime`, `uuid`,
`os`) and has ready packages for web apps (Streamlit), MySQL (mysql-connector-python), data
(pandas) and charts (Plotly).

**Q7. What is a module and how is your code organised?**
A module is a `.py` file that can be imported. Our code is split into modules by
responsibility: `auth.py` for login, `diagnosis.py` for rules, `repair_tracking.py` for the
workflow, `spare_parts.py` for inventory, and so on. `app.py` only routes users to the right
dashboard. This keeps each file small and lets four students work in parallel.

**Q8. What is a dictionary and where did you use one?**
A dictionary stores key–value pairs. `DIAGNOSIS_RULES` in `diagnosis.py` uses the issue type as
the key and the diagnosis details as the value. `ALLOWED_TRANSITIONS` in `repair_tracking.py`
maps each status to the statuses allowed next. Database rows are also returned as dictionaries
(`cursor(dictionary=True)`).

**Q9. What is a context manager (`with` block)? Where did you write one?**
A context manager runs setup code before a block and cleanup code after it, even if an error
happens. We wrote `transaction()` in `db_connection.py` with `@contextmanager`: it starts a
transaction, gives a cursor to the `with` block, commits if everything worked, and rolls back
and closes the connection if anything failed.

**Q10. How do you handle errors?**
With `try / except`. Database errors (`mysql.connector.Error`) are caught and turned into
friendly messages using their error numbers – for example 1062 (duplicate entry) becomes
*"This serial number is already registered."* Action functions return `(ok, message)` instead
of crashing, and `app.py` shows a helpful screen if MySQL cannot be reached.

# Streamlit

**Q11. What is Streamlit?**
Streamlit is a Python library that turns a Python script into a web app. You write
`st.title()`, `st.text_input()`, `st.button()`, `st.dataframe()` and Streamlit creates the HTML
page. You do not need HTML, CSS or JavaScript.

**Q12. How does Streamlit work internally? What is a "rerun"?**
Whenever the user interacts with a widget, Streamlit runs the whole script again from top to
bottom. Each widget call returns its current value. This is called a rerun. That is why the
diagnosis box updates as soon as the customer picks a different issue.

**Q13. What is `st.session_state` and why do you need it?**
Normal variables are lost on each rerun. `st.session_state` is a dictionary that survives
reruns for one browser tab. We store the logged-in user in `st.session_state["user"]` and a
success message in `st.session_state["flash_message"]`. Logout clears it.

**Q14. What is `st.form` and why use it?**
Widgets inside a form do not trigger a rerun until the submit button is pressed. All values
are sent together. We use forms for every data-entry screen (add watch, new request, assign
technician, save warranty…) so the page does not reload after every keystroke.

**Q15. How do you show charts?**
We build a pandas DataFrame from the query result, create a chart with Plotly Express (for
example `px.bar` or `px.pie`) and show it with `st.plotly_chart()`. The admin dashboard and
Reports page use this.

**Q16. Is your app real-time?**
The data is live: every page reads from MySQL each time it runs, and every change is committed
immediately. But Streamlit does not push changes to other users automatically – they see a
change when the page reruns (clicking **Refresh**, switching pages or interacting). We call
this database-backed updates with refresh-based visibility.

# MySQL and Database Management

**Q17. Why MySQL?**
It is a free, widely used relational database. Our data has clear relationships (a customer
owns watches, a watch has requests, a request uses parts), which fit naturally into related
tables with foreign keys.

**Q18. How many tables are there? Name them.**
Nine: `users`, `technicians`, `watches`, `warranties`, `repair_costs`, `service_requests`,
`repair_updates`, `spare_parts`, `repair_parts`.

**Q19. What is a primary key? A foreign key?**
A **primary key** uniquely identifies each row (e.g. `request_id`). A **foreign key** is a
column that refers to a primary key in another table (e.g. `service_requests.watch_id` refers to
`watches.watch_id`). MySQL will not allow a foreign key value that does not exist.

**Q20. Give an example of each relationship type in your database.**
One-to-one: `users` – `technicians` (UNIQUE `user_id`), `watches` – `warranties` (UNIQUE
`watch_id`). One-to-many: a customer has many watches; a request has many `repair_updates`.
Many-to-many: service requests and spare parts, through the link table `repair_parts`.

**Q21. What constraints did you use?**
`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE` (email, serial number, part code, service name),
`NOT NULL`, `DEFAULT`, `ENUM` (role, issue type, status) and `CHECK` (for example
`quantity_available >= 0`, costs ≥ 0, expiry date ≥ start date).

**Q22. Why don't you store warranty status or stock status in the table?**
Because they can be calculated from other columns. Warranty status comes from the expiry date
and today's date; stock status from quantity and minimum level. If we stored them they could
become wrong (for example a warranty that expired yesterday would still say "Active").

**Q23. What is normalisation? Is your database normalised?**
Normalisation means organising tables so each fact is stored only once, avoiding repeated
data. Our design is in third normal form for practical purposes: names live only in `users`,
watch details only in `watches`, and other tables store IDs. The only deliberate copies are
prices at the time of use (`estimated_cost`, `unit_price_at_use`), so old bills stay correct
when the admin changes prices.

**Q24. What does `ON DELETE CASCADE` mean? Where is it used?**
When a parent row is deleted, the child rows are deleted automatically. For example deleting a
service request deletes its `repair_updates` rows. For `technician_id` we used `ON DELETE SET
NULL` so requests become unassigned instead of being deleted. For `repair_parts.part_id` there
is no cascade, so a used spare part cannot be deleted.

# Backend Logic and SQL Queries

**Q25. How does Python connect to MySQL?**
Through the `mysql-connector-python` package. `get_connection()` in `db_connection.py` reads
host, port, user, password and database name from the `.env` file using `python-dotenv` and calls
`mysql.connector.connect(...)`. Every function closes its connection in a `finally` block.

**Q26. What is a parameterized query? Why is it important?**
A query with `%s` placeholders where the values are passed separately, e.g.
`fetch_all("SELECT * FROM watches WHERE customer_id = %s", (customer_id,))`. MySQL treats the
values only as data, so a user cannot inject SQL commands. This prevents **SQL injection**.
Every query in our project is parameterized.

**Q27. What is a transaction? Give an example from your project.**
A group of SQL statements that succeed or fail together (all-or-nothing). When a technician
records a spare part, we lock the part row, check stock, reduce stock and insert into
`repair_parts` in one transaction. If the insert fails, the stock reduction is rolled back, so
the data is never half-updated.

**Q28. What does `SELECT ... FOR UPDATE` do?**
Inside a transaction it locks the selected row until commit or rollback. Another user trying to
change the same row must wait. We use it before changing stock or a request's status, so two
people cannot both take the last spare part.

**Q29. Write the SQL to show each request with its customer name.**

```sql
SELECT sr.request_id, u.full_name, w.brand, w.model, sr.status
FROM service_requests sr
JOIN watches w ON w.watch_id = sr.watch_id
JOIN users u   ON u.user_id = w.customer_id;
```

**Q30. Why do you use LEFT JOIN in some queries?**
A LEFT JOIN keeps rows from the left table even when there is no match on the right. We use
it for technicians (a new request has no technician yet) and for warranties (some watches have
no warranty record). An INNER JOIN would hide those rows.

**Q31. How do you count a technician's workload?**

```sql
SELECT t.technician_id, COUNT(sr.request_id) AS active_jobs
FROM technicians t
LEFT JOIN service_requests sr ON sr.technician_id = t.technician_id
     AND sr.status NOT IN ('Completed', 'Delivered')
GROUP BY t.technician_id;
```

This is in `get_technician_workloads()` in `delay_detection.py`.

# Authentication and Security

**Q32. How do you store passwords?**
We never store the password. We store a **hash** made with PBKDF2-HMAC-SHA256 from Python's
`hashlib`, with a random 16-byte salt and 100,000 iterations, in the format
`pbkdf2_sha256$100000$salt$hash`.

**Q33. What is a salt and why is it needed?**
A salt is a random value added to the password before hashing. Two users with the same password
get different hashes, and pre-computed tables of common password hashes ("rainbow tables")
become useless.

**Q34. How does login work?**
`authenticate()` finds the user by email, hashes the typed password with the stored salt and
compares it with the stored hash using `hmac.compare_digest()`. If they match and the account is
active, the user's details (without the hash) are saved in `st.session_state["user"]`.

**Q35. How is role-based access control implemented?**
In three layers: (1) `app.py` shows only the dashboard for the user's role; (2) each dashboard
starts with `require_role(...)`, which stops the page if the role is wrong; (3) queries filter by
the logged-in user, e.g. `WHERE w.customer_id = %s` for customers and `WHERE sr.technician_id =
%s` for technicians, so even a wrong request ID returns nothing.

**Q36. Where is the database password kept?**
In a `.env` file that is read with `python-dotenv`. It is listed in `.gitignore` so it is never
uploaded. We provide `.env.example` as a template.

**Q37. How do you validate uploaded images?**
`validate_image_file()` in `utils.py` checks the extension (jpg, jpeg, png), the size (maximum
5 MB) and opens the file with Pillow to make sure it is really an image. The file is saved with
a random name in `uploads/` and only the relative path is stored in MySQL.

# Project Modules and Workflow

**Q38. Explain the repair status workflow.**
Request Submitted → Assigned → Under Repair → (Waiting for Parts ↔ Under Repair) → Completed →
Delivered. The allowed moves are in `ALLOWED_TRANSITIONS`. `update_status()` refuses illegal
jumps, requires completion notes before Completed, and writes every change into
`repair_updates` with the user and time.

**Q39. How is the estimated cost calculated?**
The issue type gives a recommended service (from `DIAGNOSIS_RULES`). Its price is read from the
`repair_costs` table, which the admin can change. If the warranty is Active and the issue is a
manufacturing-type fault (Watch Not Working or Time Accuracy Problem), the payable amount is ₹0.
The final cost is set later by the admin.

**Q40. How does delay detection work?**
`assess_delay()` checks six rules in order: finished → Normal; past expected date → Delayed;
Waiting for Parts → Potential Delay; unassigned for 2+ days → Potential Delay; technician at
maximum workload → Potential Delay; due within 1 day but not started → Potential Delay;
otherwise Normal. It uses simple `if` conditions – no machine learning.

**Q41. How do you stop stock from going negative?**
Twice: in Python, `record_part_usage()` and `adjust_stock()` lock the row and refuse if there is
not enough stock; and in MySQL, `CHECK (quantity_available >= 0)` rejects any negative value.

**Q42. Walk us through what happens when a customer submits a request.**
The image is validated and saved; `create_service_request()` checks the watch belongs to the
customer, calculates the diagnosis and expected date (today + estimated days), then in one
transaction inserts the request and its first history row. The admin sees it on the next page
load, assigns a technician, the technician updates it, and the customer sees each change after
clicking Refresh.

**Q43. How did you test the project?**
26 unit tests for pure logic, 23 integration tests against a separate MySQL test database, and an
end-to-end browser test with Playwright that registered a customer and took a request all the way
to Delivered while capturing screenshots. All tests passed, and the browser test found three
usability bugs that we fixed.

**Q44. What would you improve in the future?**
E-mail/SMS notifications on status change, online payment and PDF invoices, appointment booking,
automatic re-ordering of low-stock parts, support for several branches, and – after collecting
real labelled photos – an image model to assist diagnosis.

**Q45. What was the most difficult part?**
A good honest answer: keeping data consistent when several tables change together (solved with
transactions and row locks), and understanding Streamlit's rerun model – for example a dropdown
lost its selection when its label changed after a status update, which we found during testing
and fixed by keeping labels stable.
