"""
Project 4 - Zero-Dependency Pure Python Automation Runner & .xlsx Exporter
Does the exact same data cleaning, deduplication, validation, KPI aggregation,
and multi-sheet .xlsx generation using ONLY Python's built-in standard library,
so it runs anywhere with zero pip installs.
"""
import csv
import glob
import os
import re
import zipfile
from collections import defaultdict
from datetime import datetime
from xml.sax.saxutils import escape

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "raw_inputs")
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)


def parse_currency(val: str):
    cleaned = re.sub(r"[^0-9.\-]", "", (val or ""))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def parse_discount(val: str):
    s = (val or "").strip()
    if not s:
        return 0.0
    if s.endswith("%"):
        try:
            return float(s[:-1]) / 100.0
        except ValueError:
            return None
    try:
        num = float(s)
        return num / 100.0 if num > 1 else num
    except ValueError:
        return None


def parse_mixed_date(val: str):
    s = (val or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def normalize_country(val: str) -> str:
    c = (val or "").strip().title()
    if c == "Usa":
        return "USA"
    if c == "Uk":
        return "UK"
    return c


def col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def sheet_xml(rows):
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "<sheetData>",
    ]
    for r_idx, row in enumerate(rows, start=1):
        lines.append(f'<row r="{r_idx}">')
        for c_idx, val in enumerate(row, start=1):
            ref = f"{col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                lines.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                txt = escape(str(val if val is not None else ""))
                lines.append(f'<c r="{ref}" t="inlineStr"><is><t>{txt}</t></is></c>')
        lines.append("</row>")
    lines.append("</sheetData></worksheet>")
    return "".join(lines)


def write_minimal_xlsx(filepath: str, sheets: list):
    """Writes a valid multi-sheet .xlsx file using zipfile + OpenXML."""
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
    ]
    wb_sheets = []
    wb_rels = []
    for i, (name, _) in enumerate(sheets, start=1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
        wb_sheets.append(f'<sheet name="{escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
        )
    content_types.append("</Types>")

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(wb_sheets)}</sheets></workbook>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(wb_rels)}</Relationships>'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>'
    )

    with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        for i, (_, rows) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", sheet_xml(rows))


def run_pipeline():
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")

    seen_ids = set()
    clean_rows = []
    exception_rows = []
    raw_count = 0

    for fp in files:
        fname = os.path.basename(fp)
        with open(fp, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_count += 1
                oid = (row.get("Order ID") or "").strip()
                dt = parse_mixed_date(row.get("Order Date", ""))
                ctry = normalize_country(row.get("Country", ""))
                prod = (row.get("Product") or "").strip()
                qty_raw = (row.get("Qty") or "").strip()
                price = parse_currency(row.get("Unit Price", ""))
                disc = parse_discount(row.get("Discount", ""))
                status = (row.get("Status") or "").strip().title()

                try:
                    qty = int(float(qty_raw)) if qty_raw else None
                except ValueError:
                    qty = None

                reason = ""
                if oid in seen_ids:
                    reason = "Duplicate Order ID"
                elif dt is None:
                    reason = "Invalid Order Date"
                elif qty is None or qty <= 0:
                    reason = "Invalid or Missing Qty"
                elif price is None or price <= 0:
                    reason = "Invalid Unit Price"
                elif disc is None:
                    reason = "Invalid Discount"

                if reason:
                    exception_rows.append([oid, row.get("Order Date", ""), ctry, qty_raw, row.get("Unit Price", ""), fname, reason])
                else:
                    seen_ids.add(oid)
                    gross = round(qty * price, 2)
                    net = round(gross * (1 - disc), 2)
                    clean_rows.append([
                        oid, dt.strftime("%Y-%m-%d"), dt.strftime("%Y-%m"),
                        ctry, prod, qty, round(price, 2), round(disc, 4),
                        gross, net, status, fname
                    ])

    paid_rows = [r for r in clean_rows if r[10] == "Paid"]
    paid_rev = round(sum(r[9] for r in paid_rows), 2)
    avg_paid = round(paid_rev / len(paid_rows), 2) if paid_rows else 0.0

    by_country = defaultdict(lambda: [0, 0, 0.0])
    for r in paid_rows:
        by_country[r[3]][0] += 1
        by_country[r[3]][1] += r[5]
        by_country[r[3]][2] += r[9]

    exec_sheet = [
        ["Metric", "Value"],
        ["Raw Rows Ingested", raw_count],
        ["Valid Clean Rows", len(clean_rows)],
        ["Exceptions Flagged", len(exception_rows)],
        ["Paid Orders", len(paid_rows)],
        ["Paid Net Revenue (USD)", paid_rev],
        ["Average Paid Order Value (USD)", avg_paid],
    ]
    country_sheet = [["Country", "Paid Orders", "Units", "Net Revenue (USD)"]]
    for ctry, stats in sorted(by_country.items(), key=lambda x: x[1][2], reverse=True):
        country_sheet.append([ctry, stats[0], stats[1], round(stats[2], 2)])

    clean_header = [
        "order_id", "order_date", "order_month", "country", "product",
        "quantity", "unit_price_usd", "discount_rate", "gross_amount",
        "net_amount", "status", "source_file"
    ]
    exc_header = ["order_id", "raw_date", "country", "raw_qty", "raw_price", "source_file", "exception_reason"]

    # Export CSVs
    with open(os.path.join(OUT_DIR, "clean_orders.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(clean_header)
        w.writerows(clean_rows)

    with open(os.path.join(OUT_DIR, "exceptions_log.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(exc_header)
        w.writerows(exception_rows)

    # Export valid multi-sheet Excel workbook
    xlsx_path = os.path.join(OUT_DIR, "Automated_Executive_Report.xlsx")
    write_minimal_xlsx(xlsx_path, [
        ("Executive_Summary", exec_sheet),
        ("Country_Breakdown", country_sheet),
        ("Clean_Orders", [clean_header] + clean_rows),
        ("Exceptions_Log", [exc_header] + exception_rows),
    ])

    print(f"Processed {raw_count} raw rows -> {len(clean_rows)} clean, {len(exception_rows)} exceptions.")
    print(f"Paid Orders: {len(paid_rows)} | Paid Net Revenue: ${paid_rev:,.2f} | AOV: ${avg_paid:,.2f}")
    print(f"Generated Excel workbook: {xlsx_path}")


if __name__ == "__main__":
    run_pipeline()
