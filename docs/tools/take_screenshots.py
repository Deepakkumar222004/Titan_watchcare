"""
docs/tools/take_screenshots.py
------------------------------
Takes REAL screenshots of the running TITAN WATCHCARE app for the
documentation, by controlling a browser with Playwright.

It also works as an end-to-end test: it registers a new customer, adds a
watch, submits a repair request with a photo, lets the admin assign it,
lets the technician repair it, and checks the customer sees the result.

How to use (from the project folder):
    pip install -r docs/tools/requirements-docs.txt
    playwright install chromium
    python init_db.py --reset                 # fresh demo data
    streamlit run app.py                      # in a second terminal
    python docs/tools/take_screenshots.py

Screenshots are saved in docs/images/screenshots/
"""

import os
import sys

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

URL = os.getenv("APP_URL", "http://localhost:8501")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "images", "screenshots")
CHROME = os.getenv("CHROME_PATH")          # optional: use an installed Chrome

NEW_CUSTOMER = ("Karthik Raja", "karthik.student@example.com", "9445566778", "Karthik@2026")
NEW_WATCH = ("Titan", "Edge Ceramic", "KR-EDGE-2026", )


def make_sample_photo(path):
    """Draw a simple watch picture to use as the 'customer photo' upload."""
    img = Image.new("RGB", (480, 480), "#e9eef5")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((190, 20, 290, 460), 20, fill="#3b3b3b")            # strap
    d.ellipse((110, 110, 370, 370), fill="#c9ccd1", outline="#555", width=8)  # case
    d.ellipse((135, 135, 345, 345), fill="#f9f9f9")                           # dial
    d.line((240, 240, 240, 165), fill="#222", width=6)
    d.line((240, 240, 295, 260), fill="#222", width=5)
    d.line((150, 170, 330, 320), fill="#888", width=3)                        # "crack"
    d.line((200, 150, 260, 330), fill="#888", width=2)
    img.save(path)


class App:
    """Small helper around a Playwright page for clicking through Streamlit."""

    def __init__(self, page):
        self.page = page

    def idle(self, extra=700):
        self.page.wait_for_timeout(500)
        self.page.wait_for_function(
            "() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=30000)
        self.page.wait_for_timeout(extra)

    def shot(self, name):
        """Screenshot of the whole page (the viewport is stretched to fit)."""
        height = self.page.evaluate(
            "() => { const m = document.querySelector('[data-testid=\"stMain\"]');"
            " return m ? m.scrollHeight : document.body.scrollHeight; }")
        self.page.set_viewport_size({"width": 1400, "height": min(max(height, 900), 4000)})
        self.page.wait_for_timeout(600)
        self.page.screenshot(path=os.path.join(OUT, f"{name}.png"))
        self.page.set_viewport_size({"width": 1400, "height": 900})
        print("saved", name)

    def errors(self):
        exc = self.page.locator("[data-testid=stException]")
        if exc.count():
            raise RuntimeError("Python error on page: " + exc.first.inner_text()[:500])

    def login(self, email, password):
        self.page.goto(URL)
        self.page.wait_for_selector("text=Demo accounts", timeout=60000)
        self.idle()
        form = self.page.locator("[data-testid=stForm]").first
        form.get_by_label("Email", exact=True).fill(email)
        form.get_by_label("Password", exact=True).fill(password)
        self.page.get_by_role("button", name="Login").click()
        self.idle(1500)
        self.errors()

    def logout(self):
        self.page.get_by_role("button", name="🚪 Logout").click()
        self.idle()

    def nav(self, name):
        self.page.locator("[data-testid=stSidebar]").get_by_text(name, exact=True).click()
        self.idle()
        self.errors()

    def tab(self, name):
        self.page.get_by_role("tab", name=name).click()
        self.idle(400)

    def select(self, label, option_contains, scope=None):
        scope = scope or self.page
        box = scope.get_by_role("combobox", name=label).first
        box.click()
        self.page.wait_for_timeout(300)
        if self.page.get_by_role("option").count() == 0:
            box.press("ArrowDown")          # some dropdowns open with the keyboard
            self.page.wait_for_timeout(300)
        self.page.get_by_role("option").filter(has_text=option_contains).first.click()
        self.idle()

    def button(self, name, scope=None):
        (scope or self.page).get_by_role("button", name=name).click()
        self.idle(1200)
        self.errors()

    def expect_text(self, text):
        self.page.get_by_text(text).first.wait_for(timeout=15000)


def main():
    os.makedirs(OUT, exist_ok=True)
    photo = os.path.join(OUT, "_sample_watch_photo.png")
    make_sample_photo(photo)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        app = App(page)

        # ---------------- 1. Login + registration ----------------
        page.goto(URL)
        page.wait_for_selector("text=Demo accounts", timeout=60000)
        app.idle()
        page.get_by_text("Demo accounts (sample data)").click()
        app.idle(300)
        app.shot("01_login_page")

        app.tab("Customer Registration")
        form = page.locator("[data-testid=stForm]").nth(1)
        name, email, phone, password = NEW_CUSTOMER
        form.get_by_label("Full name").fill(name)
        form.get_by_label("Email address").fill(email)
        form.get_by_label("Mobile number (10 digits)").fill(phone)
        form.get_by_label("Password", exact=True).fill(password)
        form.get_by_label("Confirm password").fill(password)
        app.button("Create account")
        app.expect_text("Registration successful")
        app.shot("02_customer_registration")

        # ---------------- 2. New customer: watch + request ----------------
        app.login(email, password)
        app.shot("03_customer_dashboard_new")

        app.nav("My Watches")
        page.get_by_text("Register a new watch").click()
        app.idle(300)
        wform = page.locator("[data-testid=stForm]").first
        wform.get_by_label("Brand").fill(NEW_WATCH[0])
        wform.get_by_label("Model").fill(NEW_WATCH[1])
        wform.get_by_label("Serial number").fill(NEW_WATCH[2])
        app.button("Save watch")
        app.expect_text("registered successfully")
        app.shot("04_customer_add_watch")

        app.nav("New Repair Request")
        app.select("What is the problem?", "Broken Glass")
        page.get_by_label("Describe the problem (optional)").fill(
            "Glass cracked after the watch fell on the floor.")
        page.locator("input[type=file]").set_input_files(photo)
        app.idle(1200)
        app.shot("05_new_request_diagnosis")
        app.button("Submit repair request")
        app.expect_text("submitted successfully")
        app.shot("06_request_submitted")

        app.nav("Track Repair")
        app.shot("07_track_repair_submitted")
        app.logout()

        # ---------------- 3. Admin ----------------
        app.login("admin@watchcare.demo", "Admin@123")
        app.shot("08_admin_dashboard")

        app.nav("Service Requests")
        app.select("Select a request to manage", "Karthik Raja")
        app.select("Technician", "Priya Sharma")
        app.shot("09_admin_assign_technician")
        app.button("Assign technician")
        app.expect_text("assigned to Priya Sharma")

        app.nav("Warranties")
        app.select("Select watch", "KR-EDGE-2026")
        wf = page.locator("[data-testid=stForm]").first
        wf.get_by_label("Purchase store").fill("Demo World of Titan, Chennai")
        wf.get_by_label("Invoice number").fill("DEMO-INV-7001")
        app.button("Save warranty")
        app.expect_text("Warranty record created")
        app.shot("10_admin_warranties")

        app.nav("Delay Monitor")
        page.get_by_text("How is the delay warning calculated?").click()
        app.idle(300)
        app.shot("11_admin_delay_monitor")

        app.nav("Spare Parts")
        app.shot("12_admin_spare_parts")

        app.nav("Repair Costs")
        app.shot("13_admin_repair_costs")

        app.nav("Customers")
        app.shot("14_admin_customers")

        app.nav("Technicians")
        app.shot("15_admin_technicians")
        app.logout()

        # ---------------- 4. Technician ----------------
        app.login("priya.tech@watchcare.demo", "Tech@123")
        app.shot("16_technician_dashboard")

        app.nav("Assigned Requests")
        app.select("Select request", "Karthik Raja")
        app.shot("17_technician_request_details")

        app.tab("🔄 Update Status")
        sform = page.locator("[data-testid=stForm]").filter(has_text="Move to status").first
        sform.get_by_label("Note for the customer (optional)").fill("Inspection started")
        app.button("Update status", scope=sform)
        app.expect_text("Under Repair")

        app.tab("📝 Diagnosis & Completion Notes")
        nform = page.locator("[data-testid=stForm]").filter(has_text="Diagnosis notes").first
        nform.get_by_label("Diagnosis notes").fill(
            "Sapphire glass cracked. Dial and movement are not damaged.")
        nform.get_by_label("Repair completion notes").fill(
            "Replaced sapphire glass and pressure-tested the case.")
        app.button("Save notes", scope=nform)
        app.shot("18_technician_notes")

        app.tab("🔩 Spare Parts")
        pform = page.locator("[data-testid=stForm]").filter(has_text="Part used").first
        app.select("Part used", "SP-003", scope=pform)
        app.button("Record part usage", scope=pform)
        app.tab("🔩 Spare Parts")
        app.shot("19_technician_spare_parts")

        app.tab("🔄 Update Status")
        sform = page.locator("[data-testid=stForm]").filter(has_text="Move to status").first
        app.select("Move to status", "Completed", scope=sform)
        sform.get_by_label("Note for the customer (optional)").fill("Ready for pickup")
        app.button("Update status", scope=sform)
        app.tab("📜 History")
        app.shot("20_technician_status_history")
        app.logout()

        # ---------------- 5. Admin: final cost + delivery ----------------
        app.login("admin@watchcare.demo", "Admin@123")
        app.nav("Service Requests")
        app.select("Select a request to manage", "Karthik Raja")
        app.tab("💰 Final Cost")
        app.button("Save final cost")
        app.tab("🔄 Status")
        stform = page.locator("[data-testid=stForm]").filter(has_text="Move to status").first
        stform.get_by_label("Note (optional)").fill("Handed over to customer")
        app.button("Update status", scope=stform)
        app.nav("Reports")
        app.shot("21_admin_reports")
        app.logout()

        # ---------------- 6. Customer sees the result ----------------
        app.login(email, password)
        app.nav("Track Repair")
        app.expect_text("Delivered")
        app.shot("22_customer_track_delivered")
        app.nav("Service History")
        app.shot("23_customer_service_history")
        app.logout()

        app.login("anita.customer@watchcare.demo", "Customer@123")
        app.nav("Warranty")
        app.shot("24_customer_warranty")
        app.nav("Dashboard")
        app.shot("25_customer_dashboard_demo")

        browser.close()
    os.remove(photo)
    print("All screenshots saved in", OUT)


if __name__ == "__main__":
    sys.exit(main())
