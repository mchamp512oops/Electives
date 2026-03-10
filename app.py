from __future__ import annotations

import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OPTIONS_FILE = DATA_DIR / "electives.json"
SUBMISSIONS_FILE = DATA_DIR / "submissions.json"
EXCEL_FILE = DATA_DIR / "elective_submissions.xlsx"


def load_options() -> dict[str, list[str]]:
    return json.loads(OPTIONS_FILE.read_text(encoding="utf-8"))


def load_submissions() -> list[dict[str, str | list[str]]]:
    if not SUBMISSIONS_FILE.exists():
        return []
    return json.loads(SUBMISSIONS_FILE.read_text(encoding="utf-8"))


def save_submissions(rows: list[dict[str, str | list[str]]]) -> None:
    SUBMISSIONS_FILE.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def col_name(idx: int) -> str:
    name = ""
    while idx:
        idx, rem = divmod(idx - 1, 26)
        name = chr(65 + rem) + name
    return name


def make_sheet_xml(rows: list[list[str]]) -> str:
    row_xml = []
    for r, cells in enumerate(rows, start=1):
        cell_xml = []
        for c, value in enumerate(cells, start=1):
            ref = f"{col_name(c)}{r}"
            cell_xml.append(
                f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
            )
        row_xml.append(f"<row r=\"{r}\">{''.join(cell_xml)}</row>")

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(row_xml)}</sheetData></worksheet>"
    )


def rebuild_excel(submissions: list[dict[str, str | list[str]]]) -> None:
    headers = [
        "Timestamp",
        "Student Name",
        "Roll Number",
        "Green Choice 1",
        "Green Choice 2",
        "Green Choice 3",
        "Yellow Choice 1",
        "Yellow Choice 2",
        "Yellow Choice 3",
    ]
    rows = [headers]
    for entry in submissions:
        rows.append(
            [
                str(entry["timestamp"]),
                str(entry["student_name"]),
                str(entry["roll_number"]),
                *[str(x) for x in entry["green_choices"]],
                *[str(x) for x in entry["yellow_choices"]],
            ]
        )

    with ZipFile(EXCEL_FILE, "w", compression=ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>',
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Selections" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        zf.writestr("xl/worksheets/sheet1.xml", make_sheet_xml(rows))


def render_page(options: dict[str, list[str]], message: str = "") -> str:
    green = "".join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in options["green"])
    yellow = "".join(f'<option value="{escape(x)}">{escape(x)}</option>' for x in options["yellow"])
    flash = f'<div class="flash">{escape(message)}</div>' if message else ""

    return f"""<!DOCTYPE html>
<html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'>
<title>Elective Selection Portal</title>
<style>
body {{font-family: Arial, sans-serif; background:#f8fafc; margin:0;}}
.container {{max-width:900px;margin:24px auto;background:#fff;border:1px solid #ddd;padding:24px;border-radius:10px;}}
.section {{padding:16px;border-radius:8px;margin:16px 0;border:1px solid #ddd;}}
.green {{background:#e7f7e7;}} .yellow {{background:#fff8dc;}}
label {{display:block;font-weight:600;margin:8px 0 4px;}} select,input {{width:100%;padding:10px;box-sizing:border-box;}}
.grid {{display:grid;grid-template-columns:1fr 1fr;gap:12px;}} .flash {{background:#dbeafe;padding:10px;border-radius:6px;margin-bottom:12px;}}
button {{padding:12px 18px;background:#2563eb;color:white;border:none;border-radius:6px;cursor:pointer;}}
</style></head><body>
<div class='container'>
<h1>Batch Elective Selection</h1>
{flash}
<form method='post'>
<div class='grid'>
<div><label>Student Name</label><input name='student_name' required></div>
<div><label>Roll Number</label><input name='roll_number' required></div>
</div>
<div class='section green'><h2>Pre and Paraclinical Electives (Green)</h2>
<label>Choice 1</label><select name='green_choice_1' required><option value=''>-- Select elective --</option>{green}</select>
<label>Choice 2</label><select name='green_choice_2' required><option value=''>-- Select elective --</option>{green}</select>
<label>Choice 3</label><select name='green_choice_3' required><option value=''>-- Select elective --</option>{green}</select>
</div>
<div class='section yellow'><h2>Clinical Electives (Yellow)</h2>
<label>Choice 1</label><select name='yellow_choice_1' required><option value=''>-- Select elective --</option>{yellow}</select>
<label>Choice 2</label><select name='yellow_choice_2' required><option value=''>-- Select elective --</option>{yellow}</select>
<label>Choice 3</label><select name='yellow_choice_3' required><option value=''>-- Select elective --</option>{yellow}</select>
</div>
<button type='submit'>Submit Electives</button>
</form></div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        options = load_options()
        page = render_page(options)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(content_length).decode("utf-8")
        form = parse_qs(payload)

        student_name = form.get("student_name", [""])[0].strip()
        roll_number = form.get("roll_number", [""])[0].strip()
        green_choices = [form.get(f"green_choice_{i}", [""])[0] for i in range(1, 4)]
        yellow_choices = [form.get(f"yellow_choice_{i}", [""])[0] for i in range(1, 4)]

        message = "Your elective choices were saved successfully."
        if not student_name or not roll_number:
            message = "Please enter your name and roll number."
        elif "" in green_choices + yellow_choices:
            message = "Please fill all elective choices."
        elif len(set(green_choices)) != 3 or len(set(yellow_choices)) != 3:
            message = "Please select three unique electives in each section."
        else:
            submissions = load_submissions()
            submissions.append(
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "student_name": student_name,
                    "roll_number": roll_number,
                    "green_choices": green_choices,
                    "yellow_choices": yellow_choices,
                }
            )
            save_submissions(submissions)
            rebuild_excel(submissions)

        options = load_options()
        page = render_page(options, message)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))


if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    if not SUBMISSIONS_FILE.exists():
        save_submissions([])
    if not EXCEL_FILE.exists():
        rebuild_excel([])

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Server running at http://{host}:{port}")
    server.serve_forever()
