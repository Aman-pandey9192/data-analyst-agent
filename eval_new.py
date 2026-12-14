import time

from agent import answer
from data import read_csv, to_duckdb

D = "(SELECT DISTINCT * FROM data)"  # data without duplicate rows
CITY = "LOWER(TRIM(city))"

# (question, SQL that gives the correct answer)
TESTS = [
    ("How many unique leads have status Lost?", f"SELECT COUNT(*) FROM {D} WHERE status='Lost'"),
    ("How many unique leads want a 2BHK?", f"SELECT COUNT(*) FROM {D} WHERE property_type='2BHK'"),
    ("How many unique leads are missing a budget?", f"SELECT COUNT(*) FROM {D} WHERE budget_lakh IS NULL"),
    ("Unique leads per property type", f"SELECT property_type, COUNT(*) FROM {D} GROUP BY 1"),
    ("Unique Booked leads per city", f"SELECT {CITY}, COUNT(*) FROM {D} WHERE status='Booked' GROUP BY 1"),
    ("Unique leads per source, excluding missing sources", f"SELECT source, COUNT(*) FROM {D} WHERE source IS NOT NULL GROUP BY 1"),
    ("How many unique leads have a budget above 200 lakh?", f"SELECT COUNT(*) FROM {D} WHERE budget_lakh>200"),
    ("How many unique leads have a budget between 50 and 100 lakh, inclusive?", f"SELECT COUNT(*) FROM {D} WHERE budget_lakh BETWEEN 50 AND 100"),
    ("Lowest budget in lakh", "SELECT MIN(budget_lakh) FROM data"),
    ("Median budget of unique leads", f"SELECT MEDIAN(budget_lakh) FROM {D}"),
    ("Average budget of unique leads, excluding budgets above 1000 lakh", f"SELECT AVG(budget_lakh) FROM {D} WHERE budget_lakh<=1000"),
    ("What percentage of unique leads are Booked? Give only the percentage", f"SELECT 100.0*COUNT(*) FILTER (status='Booked')/COUNT(*) FROM {D}"),
    ("How many unique leads are from Mumbai only, not Navi Mumbai?", f"SELECT COUNT(*) FROM {D} WHERE {CITY}='mumbai'"),
    ("How many unique leads are dated in March 2026?", f"SELECT COUNT(*) FROM {D} WHERE lead_date LIKE '2026-03%'"),
    ("How many unique Website leads are in Site Visit status?", f"SELECT COUNT(*) FROM {D} WHERE source='Website' AND status='Site Visit'"),
    ("Show the lead_id of every unique lead with a budget above 1000 lakh", f"SELECT lead_id FROM {D} WHERE budget_lakh>1000"),
    ("How many different status values are there?", "SELECT COUNT(DISTINCT status) FROM data"),
    ("Earliest and latest lead date", "SELECT MIN(lead_date), MAX(lead_date) FROM data"),
    ("How many lead_id values appear more than once?", "SELECT COUNT(*) FROM (SELECT lead_id FROM data GROUP BY 1 HAVING COUNT(*)>1)"),
    ("Unique leads per quarter of 2026, as quarter number and count", f"SELECT QUARTER(CAST(lead_date AS DATE)), COUNT(*) FROM {D} GROUP BY 1"),
]


def normalise(df):
    """Ignore column names, row order, letter case and tiny rounding."""
    def clean(v):
        if isinstance(v, str):
            return v.strip().lower()
        try:
            return f"{float(v):.1f}"
        except (TypeError, ValueError):
            return str(v)
    return sorted(tuple(clean(v) for v in row) for row in df.itertuples(index=False))


with open("test_leads.csv", "rb") as f:
    con = to_duckdb(read_csv(f))

passed = 0
for question, sql in TESTS:
    expected = normalise(con.execute(sql).df())
    reply = answer(con, question, "")
    ok = reply["result"] is not None and normalise(reply["result"]) == expected
    passed += ok
    print("PASS" if ok else "FAIL", "-", question)
    if not ok:
        print("   ", reply["sql"], reply["message"], reply["error"])
    time.sleep(6)  # stay within free-tier rate limits

print(f"\nAccuracy: {passed}/{len(TESTS)}")