"""
Project 3: HR Analytics Dashboard - Synthetic Dataset Generator
Generates hr_employees.csv, hr_performance_surveys.csv, and hr_analytics.db.
"""
import csv
import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(2026)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def generate_hr_data(n=500):
    depts = {
        "Engineering": [("Software Engineer", 85000), ("Senior Engineer", 120000), ("QA Analyst", 68000)],
        "Sales": [("Account Executive", 72000), ("SDR", 52000), ("Sales Manager", 105000)],
        "Operations": [("Ops Specialist", 56000), ("Supply Analyst", 64000), ("Ops Lead", 88000)],
        "Customer Success": [("Support Specialist", 48000), ("CSM", 70000)],
        "Marketing": [("Growth Marketer", 68000), ("Content Strategist", 60000)],
        "Finance & HR": [("Financial Analyst", 76000), ("HR Generalist", 62000)],
    }
    locations = ["Remote - US", "London", "Bengaluru", "Chennai", "Toronto"]
    genders = ["Female", "Male", "Non-Binary"]
    attrition_reasons = ["Compensation", "Career Growth", "Manager Fit", "Work-Life Balance", "Relocation"]

    emp_rows = []
    perf_rows = []
    ref_date = date(2026, 11, 30)

    for i in range(1, n + 1):
        eid = f"EMP-{i:04d}"
        dept = random.choices(list(depts.keys()), weights=[0.30, 0.22, 0.18, 0.14, 0.08, 0.08])[0]
        role, base_sal = random.choice(depts[dept])
        loc = random.choices(locations, weights=[0.28, 0.20, 0.22, 0.18, 0.12])[0]
        gender = random.choices(genders, weights=[0.46, 0.51, 0.03])[0]
        age = random.randint(22, 56)
        hire_dt = date(2020, 1, 1) + timedelta(days=random.randint(0, 2400))
        if hire_dt > ref_date - timedelta(days=30):
            hire_dt = ref_date - timedelta(days=random.randint(45, 365))

        salary = int(base_sal * random.uniform(0.88, 1.22))
        overtime_hrs_mo = random.choices([0, 5, 12, 22, 32], weights=[0.42, 0.25, 0.18, 0.10, 0.05])[0]
        engagement_score = random.choices([1, 2, 3, 4, 5], weights=[0.06, 0.12, 0.28, 0.36, 0.18])[0]
        perf_rating = random.choices([2, 3, 4, 5], weights=[0.08, 0.42, 0.36, 0.14])[0]
        years_since_promo = round(random.uniform(0.2, 4.8), 1)

        # Realistic attrition probability driven by overtime, low engagement, and stagnant promotion
        attr_prob = 0.08
        if overtime_hrs_mo >= 22:
            attr_prob += 0.16
        if engagement_score <= 2:
            attr_prob += 0.18
        if years_since_promo >= 3.2:
            attr_prob += 0.09
        if dept == "Sales":
            attr_prob += 0.05

        left_company = 1 if random.random() < min(attr_prob, 0.65) else 0
        if left_company:
            max_tenure = max(30, (ref_date - hire_dt).days)
            term_dt = hire_dt + timedelta(days=random.randint(30, max_tenure))
            term_str = term_dt.isoformat()
            reason = random.choices(attrition_reasons, weights=[0.30, 0.28, 0.16, 0.18, 0.08])[0]
            tenure_days = (term_dt - hire_dt).days
        else:
            term_str = ""
            reason = ""
            tenure_days = (ref_date - hire_dt).days

        tenure_years = round(tenure_days / 365.25, 2)
        emp_rows.append((
            eid, dept, role, loc, gender, age,
            hire_dt.isoformat(), term_str, left_company, reason,
            salary, round(tenure_years, 2), overtime_hrs_mo
        ))
        perf_rows.append((
            eid, perf_rating, engagement_score, years_since_promo,
            random.randint(4, 48)  # training_hours_ytd
        ))

    with open(os.path.join(DATA_DIR, "hr_employees.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "employee_id", "department", "job_role", "location", "gender", "age",
            "hire_date", "termination_date", "attrition_flag", "attrition_reason",
            "annual_salary_usd", "tenure_years", "avg_overtime_hrs_month"
        ])
        w.writerows(emp_rows)

    with open(os.path.join(DATA_DIR, "hr_performance_surveys.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "employee_id", "performance_rating", "engagement_score",
            "years_since_last_promotion", "training_hours_ytd"
        ])
        w.writerows(perf_rows)

    db_path = os.path.join(DATA_DIR, "hr_analytics.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE hr_employees (
            employee_id TEXT PRIMARY KEY,
            department TEXT,
            job_role TEXT,
            location TEXT,
            gender TEXT,
            age INTEGER,
            hire_date TEXT,
            termination_date TEXT,
            attrition_flag INTEGER,
            attrition_reason TEXT,
            annual_salary_usd INTEGER,
            tenure_years REAL,
            avg_overtime_hrs_month INTEGER
        );
        CREATE TABLE hr_performance_surveys (
            employee_id TEXT PRIMARY KEY,
            performance_rating INTEGER,
            engagement_score INTEGER,
            years_since_last_promotion REAL,
            training_hours_ytd INTEGER
        );
    """)
    cur.executemany("INSERT INTO hr_employees VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", emp_rows)
    cur.executemany("INSERT INTO hr_performance_surveys VALUES (?,?,?,?,?)", perf_rows)
    conn.commit()
    conn.close()

    leavers = sum(r[8] for r in emp_rows)
    print(f"Generated {len(emp_rows)} employees ({leavers} leavers, {leavers/len(emp_rows)*100:.1f}% attrition) in {db_path}")


if __name__ == "__main__":
    generate_hr_data()
