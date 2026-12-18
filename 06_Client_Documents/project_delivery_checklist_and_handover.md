# Project Delivery Checklist & Handover Document

## Pre-Delivery QA Checklist (Internal)
- [ ] **Row & Total Reconciliation:** Verified Power BI / Python / SQL totals match raw source Excel/DB totals for at least 3 sample months.
- [ ] **Edge-Case Check:** Excluded cancelled/returned orders where applicable; handled divide-by-zero with `DIVIDE()` / `NULLIF()`.
- [ ] **Data Hygiene:** Removed trailing spaces, normalized dates to `YYYY-MM-DD`, logged exceptions separately.
- [ ] **Visual Polish:** Consistent alignment, readable font sizes (>=10pt), clear chart titles, currency symbols & decimal precision verified.
- [ ] **Documentation:** `README.md` explains exact refresh/run steps in plain English.
- [ ] **Walkthrough Video:** Recorded 5-minute Loom/OBS walkthrough demonstrating filters, KPI definitions, and refresh workflow.

---

## Client Handover Note (Send With Final Files)
Hi [Client Name],

Your **[Project Name]** is complete and verified! Attached / linked below are your deliverables:
1. **Main Deliverable:** `[dashboard.pbix / report_automation.py / analytics_queries.sql]`
2. **Sample Verified Output:** `[Automated_Report.xlsx / CSV outputs]`
3. **Documentation (`README.md`):** Step-by-step instructions to refresh or re-run with new data.
4. **Walkthrough Video:** `[Link]` (covers KPI definitions and how to use each view).

**How to Refresh Next Week:**
1. Drop new CSV/Excel exports into `raw_inputs/` (or update your database connection).
2. Click **Refresh** in Power BI Desktop (or run `python run_report.py`).

Please review everything over the next 3 business days and let me know if any minor tweaks are needed within our included revision round.
