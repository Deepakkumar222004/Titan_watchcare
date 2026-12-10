"""
docs/tools/generate_docs.py
---------------------------
Turns the editable Markdown files in docs/markdown/ into PDF files in docs/,
and draws the Mermaid diagrams (including docs/ER_Diagram.png).

How it works:
  1. Every ```mermaid ... ``` block in the Markdown is drawn to a PNG image
     using mermaid.js inside a headless Chromium browser (Playwright).
  2. The Markdown is converted to HTML with the "markdown" Python package,
     and each mermaid block is replaced by its PNG image.
  3. A cover page, a table of contents and some CSS styling are added.
  4. Chromium "prints" the HTML page to PDF (page.pdf()).

How to use (from the project folder):
    pip install -r docs/tools/requirements-docs.txt
    playwright install chromium
    python docs/tools/generate_docs.py

Edit the .md files, then run this script again to rebuild the PDFs.
"""

import hashlib
import html
import os
import re
from datetime import date

import markdown
from playwright.sync_api import sync_playwright

TOOLS = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(TOOLS)
ROOT = os.path.dirname(DOCS)
MD_DIR = os.path.join(DOCS, "markdown")
DIAGRAM_DIR = os.path.join(DOCS, "images", "diagrams")
LOGO = os.path.join(ROOT, "assets", "logo.png")
MERMAID_JS = os.path.join(TOOLS, "assets", "mermaid.min.js")
MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
CHROME = os.getenv("CHROME_PATH")          # optional: use an installed Chrome

# Markdown file -> (PDF name, title on the cover, subtitle)
DOCUMENTS = [
    ("User_Manual.md", "User_Manual.pdf", "User Manual",
     "Installation, setup and step-by-step use for customers, technicians and admins"),
    ("Project_Documentation.md", "Project_Documentation.pdf", "Project Documentation",
     "Abstract, problem statement, system design, implementation and conclusion"),
    ("Backend_Explanation.md", "Backend_Explanation.pdf", "Backend Explanation",
     "How the Python code, Streamlit and MySQL work together, with real-time data flow"),
    ("Database_Documentation.md", "Database_Documentation.pdf", "Database Documentation",
     "Tables, columns, keys, relationships, ER diagram and example SQL queries"),
    ("Testing_Report.md", "Testing_Report.pdf", "Testing Report",
     "Test plan, test cases with expected and actual results, automated test output"),
    ("Viva_Questions.md", "Viva_Questions.pdf", "Viva Preparation",
     "Questions and simple answers on Python, Streamlit, MySQL and the project"),
]

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
body { font-family: "Segoe UI", "Noto Sans", "DejaVu Sans", Arial, sans-serif;
       font-size: 10.5pt; line-height: 1.55; color: #1b2433; }
h1 { color: #13204a; font-size: 20pt; border-bottom: 3px solid #1f4fc9;
     padding-bottom: 4px; margin-top: 0; page-break-before: always; }
h1.first { page-break-before: avoid; }
h2 { color: #1f4fc9; font-size: 14.5pt; margin-top: 22px; border-bottom: 1px solid #dfe6f0;
     padding-bottom: 2px; page-break-after: avoid; }
h3 { color: #13204a; font-size: 12pt; margin-top: 16px; page-break-after: avoid; }
h4 { color: #13204a; font-size: 11pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
a { color: #1f4fc9; text-decoration: none; }
code { font-family: "Cascadia Mono", Consolas, "DejaVu Sans Mono", monospace; font-size: 9pt;
       background: #f2f6fb; padding: 1px 4px; border-radius: 3px; }
pre { background: #f6f8fb; border: 1px solid #dfe6f0; border-left: 4px solid #1f4fc9;
      padding: 9px 11px; border-radius: 4px; white-space: pre-wrap; word-wrap: break-word;
      page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 8.6pt; line-height: 1.45; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 14px; font-size: 9.3pt;
        page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #13204a; color: white; text-align: left; padding: 5px 7px; }
td { border: 1px solid #dfe6f0; padding: 4px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #f7f9fc; }
blockquote { margin: 10px 0; padding: 8px 12px; background: #eef4ff;
             border-left: 4px solid #12a99a; color: #13204a; page-break-inside: avoid; }
blockquote p { margin: 3px 0; }
img { max-width: 100%; }
img.screenshot { display: block; margin: 10px auto 2px; max-height: 20cm; width: auto;
                 border: 1px solid #cfd8e3; box-shadow: 0 1px 4px rgba(0,0,0,0.12); }
img.diagram { display: block; margin: 10px auto 2px; max-height: 21cm; width: auto; }
p.caption { text-align: center; font-size: 9pt; color: #5a6578; font-style: italic;
            margin-top: 2px; page-break-before: avoid; }
p:has(> img) { page-break-inside: avoid; }
hr { border: none; border-top: 1px solid #dfe6f0; margin: 18px 0; }
.cover { height: 255mm; display: flex; flex-direction: column; align-items: center;
         justify-content: center; text-align: center; page-break-after: always; }
.cover img { width: 62mm; margin-bottom: 8mm; }
.cover .app { font-size: 30pt; font-weight: 800; color: #13204a; letter-spacing: 1px; }
.cover .tag { font-size: 12pt; color: #46536b; margin-top: 2mm; }
.cover .doc { font-size: 22pt; font-weight: 700; color: #1f4fc9; margin-top: 16mm; }
.cover .sub { font-size: 11pt; color: #46536b; margin-top: 3mm; max-width: 140mm; }
.cover .meta { font-size: 10pt; color: #46536b; margin-top: 22mm; line-height: 1.7; }
.cover .note { font-size: 8.5pt; color: #7a8599; margin-top: 14mm; max-width: 150mm; }
.toc { page-break-after: always; }
.toc h1 { page-break-before: avoid; }
.toc ol { font-size: 11pt; line-height: 2; }
"""

MERMAID_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<script>{script}</script>
<style>body{{margin:0;background:white;font-family:"Segoe UI","Noto Sans","DejaVu Sans",Arial;}}
#box{{display:inline-block;padding:12px;}}</style></head>
<body><div id="box"><pre class="mermaid">{code}</pre></div>
<script>
mermaid.initialize({{startOnLoad:false, theme:"base", securityLevel:"loose",
  themeVariables:{{primaryColor:"#eaf1ff", primaryBorderColor:"#1f4fc9",
  primaryTextColor:"#13204a", lineColor:"#46536b", fontSize:"15px",
  secondaryColor:"#e6f7f4", tertiaryColor:"#f6f8fb"}},
  er:{{useMaxWidth:false}}, flowchart:{{useMaxWidth:false}}, sequence:{{useMaxWidth:false}},
  state:{{useMaxWidth:false}}}});
mermaid.run().then(()=>{{document.body.setAttribute("data-done","1");}})
  .catch(e=>{{document.body.setAttribute("data-error", String(e));}});
</script></body></html>"""


def mermaid_script():
    """Local copy of mermaid.js if present, otherwise download it from the CDN."""
    if os.path.exists(MERMAID_JS):
        with open(MERMAID_JS, encoding="utf-8") as f:
            return f.read()
    print("mermaid.min.js not found locally - loading it from the internet (CDN).")
    return f'</script><script src="{MERMAID_CDN}">'


def render_mermaid(browser, script, code, out_path, scale=2):
    """Draw one Mermaid diagram and save it as a PNG."""
    page = browser.new_page(device_scale_factor=scale, viewport={"width": 1600, "height": 1200})
    page.set_content(MERMAID_PAGE.format(script=script, code=html.escape(code)))
    page.wait_for_function("document.body.hasAttribute('data-done') || "
                           "document.body.hasAttribute('data-error')", timeout=60000)
    error = page.get_attribute("body", "data-error")
    if error:
        raise RuntimeError(f"Mermaid error in diagram:\n{code}\n{error}")
    page.locator("#box").screenshot(path=out_path)
    page.close()


def build_html(md_text, title, subtitle, mermaid_images):
    """Markdown -> one complete HTML page (cover + contents + body)."""
    counter = iter(mermaid_images)

    def replace_mermaid(match):
        caption = match.group(1).strip() if match.group(1) else ""
        path = os.path.relpath(next(counter), MD_DIR).replace(os.sep, "/")
        return f"![{caption or 'Diagram'}]({path}){{.diagram}}"

    text = re.sub(r"```mermaid[^\n]*\n(?:%%\s*caption:\s*(.*?)\n)?.*?```", replace_mermaid,
                  md_text, flags=re.S)
    # Screenshots get a border; all other images keep their own class
    text = re.sub(r"(!\[[^\]]*\]\(\.\./images/screenshots/[^)]+\))(?!\{)", r"\1{.screenshot}", text)

    body = markdown.markdown(text, extensions=["tables", "fenced_code", "attr_list",
                                               "sane_lists", "toc"])
    body = body.replace("<h1", "<h1 class='first'", 1)
    headings = re.findall(r"<h1[^>]*>(.*?)</h1>", body)
    toc = "".join(f"<li>{h}</li>" for h in headings)
    logo = os.path.relpath(LOGO, MD_DIR).replace(os.sep, "/")
    cover = f"""
    <div class="cover">
      <img src="{logo}" alt="logo">
      <div class="app">TITAN WATCHCARE</div>
      <div class="tag">Intelligent Watch Service and Lifecycle Management Platform</div>
      <div class="doc">{title}</div>
      <div class="sub">{subtitle}</div>
      <div class="meta">College Final-Year Project<br>
        Python · Streamlit · MySQL<br>{date.today():%B %Y}</div>
      <div class="note">Independent student project for learning purposes. Not an official
        Titan Company product and not connected to any Titan systems.</div>
    </div>"""
    contents = f"<div class='toc'><h1>Contents</h1><ol>{toc}</ol></div>"
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{title}</title>"
            f"<style>{CSS}</style></head><body>{cover}{contents}{body}</body></html>")


def main():
    os.makedirs(DIAGRAM_DIR, exist_ok=True)
    script = mermaid_script()
    used_images = set()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()

        for md_name, pdf_name, title, subtitle in DOCUMENTS:
            md_path = os.path.join(MD_DIR, md_name)
            with open(md_path, encoding="utf-8") as f:
                md_text = f.read()

            # 1. Draw every mermaid diagram in this document
            images = []
            blocks = re.findall(r"```mermaid[^\n]*\n(.*?)```", md_text, flags=re.S)
            for code in blocks:
                # the file name changes when the diagram OR the drawing settings change
                digest = hashlib.md5((code + MERMAID_PAGE).encode()).hexdigest()[:8]
                out = os.path.join(DIAGRAM_DIR, f"{md_name[:-3]}_{digest}.png")
                if not os.path.exists(out):
                    render_mermaid(browser, script, code, out)
                images.append(out)
                used_images.add(os.path.basename(out))
                if "%% ER_DIAGRAM" in code:    # the main ER diagram also goes to docs/
                    render_mermaid(browser, script, code,
                                   os.path.join(DOCS, "ER_Diagram.png"), scale=3)
                    print("saved ER_Diagram.png")

            # 2-4. Markdown -> HTML -> PDF
            page_html = build_html(md_text, title, subtitle, images)
            temp_html = os.path.join(MD_DIR, f"_{md_name[:-3]}.html")
            with open(temp_html, "w", encoding="utf-8") as f:
                f.write(page_html)
            page = browser.new_page()
            page.goto("file:///" + temp_html.replace(os.sep, "/").lstrip("/"))
            page.wait_for_load_state("networkidle")
            page.pdf(
                path=os.path.join(DOCS, pdf_name), format="A4", print_background=True,
                margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"},
                display_header_footer=True,
                header_template="<div></div>",
                footer_template=(
                    "<div style='font-size:8px; width:100%; padding:0 15mm; color:#7a8599; "
                    "display:flex; justify-content:space-between; font-family:Arial;'>"
                    f"<span>TITAN WATCHCARE · {title}</span>"
                    "<span>Page <span class='pageNumber'></span> of "
                    "<span class='totalPages'></span></span></div>"),
            )
            page.close()
            os.remove(temp_html)
            print("saved", pdf_name)
        browser.close()

    # Remove old diagram images that no document uses any more
    for name in os.listdir(DIAGRAM_DIR):
        if name.endswith(".png") and name not in used_images:
            os.remove(os.path.join(DIAGRAM_DIR, name))


if __name__ == "__main__":
    main()
