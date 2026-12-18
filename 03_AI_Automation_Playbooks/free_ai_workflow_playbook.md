# Phase 3: Zero-Cost AI Automation Playbook

All tools listed below have **genuinely free tiers (₹0)** as of 2026:
- **AI Assistants:** ChatGPT Free, Claude Free, Google AI Studio / Gemini Free (for long context, code, SQL, DAX, proposals)
- **Coding & Execution:** VS Code (Free), Python 3 / Anaconda (Free), SQLite / DB Browser for SQLite (Free), Power BI Desktop (Free)
- **Docs & Walkthroughs:** Google Docs/Sheets (Free), Loom Free (up to 5-min screen videos) or OBS Studio (unlimited free local recording)

> **Privacy Rule:** Never paste real client PII, passwords, or sensitive customer emails into public AI tools. Always replace client names/emails with anonymized sample rows first.

---

## 1. Data Cleaning Automation
- **Workflow:** Paste 5–10 anonymized sample rows + column headers into Claude/Gemini Free and ask for a reusable Pandas or Power Query M cleaning script.
- **Prompt Template:**
```text
Act as a senior Python data engineer. Here are the column names and 5 anonymized sample rows from a client's messy CSV: [PASTE].
List all data quality issues you spot (dates, currency symbols, whitespace, duplicates, nulls).
Write a complete Python script using pandas and numpy that cleans all files in a folder, logs rejected rows to exceptions.csv with a reason column, and exports clean_data.csv.
```

## 2. Excel Report Generation
- **Workflow:** Pair Python (`openpyxl`) with AI to generate styled multi-tab workbooks automatically.
- **Prompt Template:**
```text
Write a Python script using pandas and openpyxl that reads clean_data.csv, creates 3 Excel sheets (Executive_Summary, Category_Breakdown, Clean_Data), adds SUM/AVERAGE Excel formulas in the summary tab, formats headers in #1E3A8A with white bold text, applies currency formatting, and auto-fits column widths.
```

## 3. Python Coding Assistance
- **Workflow:** Use AI to write unit tests and edge-case handling (`try/except`, logging, empty CSV checks) so client scripts never crash silently.
- **Prompt Template:**
```text
Review this Python automation script for production edge cases (empty files, missing columns, encoding issues like UTF-8-SIG/Latin-1, divide-by-zero). Return the hardened version with clear logging and a 5-line CLI usage guide.
```

## 4. SQL Query Generation
- **Workflow:** Share your `CREATE TABLE` schema (no real data needed) and ask for CTE-based queries.
- **Prompt Template:**
```text
Given this SQL schema: [PASTE SCHEMA].
Write SQL queries using CTEs and window functions for: (1) MoM revenue growth %, (2) 3-month cohort retention, (3) RFM customer segmentation, and (4) top 10 accounts by lifetime value. Target dialect: PostgreSQL / SQLite.
```

## 5. Power BI DAX Assistance
- **Workflow:** Describe your Star Schema tables and relationship directions before requesting DAX.
- **Prompt Template:**
```text
My Power BI star schema has fact_sales[order_date] linked 1:* from dim_date[Date], plus dim_products and dim_stores.
Write clean DAX measures using DIVIDE() and VAR/RETURN for: Net Sales (excluding is_returned=1), Profit Margin %, YoY Sales Growth %, and Top Store Name by Net Sales.
```

## 6. Client Proposal Writing
- **Workflow:** Paste the client's job post + your chosen portfolio project link.
- **Prompt Template:**
```text
Here is a client job post: [PASTE JOB].
Write a concise 150-word Upwork/email proposal in plain English. Lead with the exact business problem they mentioned, explain my 3-step approach using [Power BI / Python / SQL], mention my matching portfolio demo [PROJECT NAME], and end with one low-friction question. Avoid buzzwords and fake claims.
```

## 7. Project Documentation (README & Handover)
- **Workflow:** Paste your final `.py` or `.sql` file and generate client-friendly instructions.
- **Prompt Template:**
```text
Read this code and write a non-technical client handover README.md with: (1) What this script does in 2 sentences, (2) Folder setup, (3) Exact command to run it, (4) Where output files appear, and (5) Common troubleshooting steps.
```

## 8. Business Report Creation (Executive Insights)
- **Workflow:** Paste aggregated summary tables (never raw PII) and generate an executive memo.
- **Prompt Template:**
```text
Here are the aggregated KPI tables from a client's sales/HR analysis: [PASTE SUMMARY TABLE].
Write a 1-page Executive Summary with: 3 headline findings (with exact numbers), 2 biggest revenue/cost leaks, and 3 concrete actions for next month. Keep language crisp and practical.
```
