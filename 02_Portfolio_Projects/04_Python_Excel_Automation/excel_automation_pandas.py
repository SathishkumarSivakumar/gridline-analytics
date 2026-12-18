"""
Project 4 - Production Pandas + NumPy + OpenPyXL Automation Pipeline
Ingests all CSVs from raw_inputs/, cleans & validates data, flags exceptions,
computes executive KPIs, and writes a formatted multi-sheet Excel report.
Requires: pandas, numpy, openpyxl (standard Anaconda/data stack).
"""
import glob
import os
import re
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "raw_inputs")
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)


def parse_currency(val) -> float:
    if pd.isna(val):
        return np.nan
    cleaned = re.sub(r"[^0-9.\-]", "", str(val))
    try:
        return float(cleaned) if cleaned else np.nan
    except ValueError:
        return np.nan


def parse_discount(val) -> float:
    if pd.isna(val) or str(val).strip() == "":
        return 0.0
    s = str(val).strip()
    if s.endswith("%"):
        try:
            return float(s[:-1]) / 100.0
        except ValueError:
            return np.nan
    try:
        num = float(s)
        return num / 100.0 if num > 1 else num
    except ValueError:
        return np.nan


def parse_mixed_date(val):
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return pd.to_datetime(s, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def run_pipeline():
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")

    frames = []
    for fp in files:
        df = pd.read_csv(fp, dtype=str)
        df["source_file"] = os.path.basename(fp)
        frames.append(df)

    raw = pd.concat(frames, ignore_index=True)
    raw.columns = [c.strip().lower().replace(" ", "_") for c in raw.columns]

    # Track duplicates
    dup_mask = raw.duplicated(subset=["order_id"], keep="first")
    raw["parsed_date"] = raw["order_date"].apply(parse_mixed_date)
    raw["country_clean"] = raw["country"].astype(str).str.strip().str.title().replace({"Usa": "USA", "Uk": "UK"})
    raw["product_clean"] = raw["product"].astype(str).str.strip()
    raw["qty_num"] = pd.to_numeric(raw["qty"], errors="coerce")
    raw["unit_price_num"] = raw["unit_price"].apply(parse_currency)
    raw["discount_rate"] = raw["discount"].apply(parse_discount)
    raw["status_clean"] = raw["status"].astype(str).str.strip().str.title()

    # Exception detection
    invalid_reason = np.where(
        dup_mask, "Duplicate Order ID",
        np.where(raw["parsed_date"].isna(), "Invalid Order Date",
        np.where(raw["qty_num"].isna() | (raw["qty_num"] <= 0), "Invalid or Missing Qty",
        np.where(raw["unit_price_num"].isna() | (raw["unit_price_num"] <= 0), "Invalid Unit Price", "")))
    )
    raw["exception_reason"] = invalid_reason

    exceptions = raw[raw["exception_reason"] != ""].copy()
    clean = raw[raw["exception_reason"] == ""].copy()

    clean["gross_amount"] = (clean["qty_num"] * clean["unit_price_num"]).round(2)
    clean["net_amount"] = (clean["gross_amount"] * (1 - clean["discount_rate"])).round(2)
    clean["order_month"] = clean["parsed_date"].dt.strftime("%Y-%m")
    clean["order_date_iso"] = clean["parsed_date"].dt.strftime("%Y-%m-%d")

    clean_out = clean[[
        "order_id", "order_date_iso", "order_month", "country_clean",
        "product_clean", "qty_num", "unit_price_num", "discount_rate",
        "gross_amount", "net_amount", "status_clean", "source_file"
    ]].rename(columns={
        "order_date_iso": "order_date",
        "country_clean": "country",
        "product_clean": "product",
        "qty_num": "quantity",
        "unit_price_num": "unit_price_usd",
        "status_clean": "status",
    })

    paid_only = clean_out[clean_out["status"] == "Paid"]
    exec_summary = pd.DataFrame([
        {"Metric": "Raw Rows Ingested", "Value": len(raw)},
        {"Metric": "Valid Clean Rows", "Value": len(clean_out)},
        {"Metric": "Exceptions Flagged", "Value": len(exceptions)},
        {"Metric": "Paid Orders", "Value": len(paid_only)},
        {"Metric": "Paid Net Revenue (USD)", "Value": round(float(paid_only["net_amount"].sum()), 2)},
        {"Metric": "Average Paid Order Value (USD)", "Value": round(float(paid_only["net_amount"].mean()), 2) if len(paid_only) else 0.0},
    ])

    country_summary = (
        paid_only.groupby("country", as_index=False)
        .agg(orders=("order_id", "count"), units=("quantity", "sum"), net_revenue_usd=("net_amount", "sum"))
        .sort_values("net_revenue_usd", ascending=False)
    )

    out_xlsx = os.path.join(OUT_DIR, "Automated_Executive_Report_Pandas.xlsx")
    with pd.ExcelWriter(out_xlsx, engine="openpyxl") as writer:
        exec_summary.to_excel(writer, sheet_name="Executive_Summary", index=False)
        country_summary.to_excel(writer, sheet_name="Country_Breakdown", index=False)
        clean_out.to_excel(writer, sheet_name="Clean_Orders", index=False)
        exceptions[["order_id", "order_date", "country", "qty", "unit_price", "source_file", "exception_reason"]].to_excel(
            writer, sheet_name="Exceptions_Log", index=False
        )

    # Style header rows with OpenPyXL
    wb = load_workbook(out_xlsx)
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 34)
        ws.freeze_panes = "A2"
    wb.save(out_xlsx)
    print(f"Saved Pandas/OpenPyXL report to {out_xlsx}")


if __name__ == "__main__":
    run_pipeline()
