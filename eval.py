import time

from agent import answer
from data import read_csv, to_duckdb

D = "(SELECT DISTINCT * FROM data)"  # data without duplicate rows
CITY = "LOWER(TRIM(city))"

# (question, SQL that gives the correct answer)
TESTS = [
    ("How many unique leads are there?", f"SELECT COUNT(*) FROM {D}"),
    ("How many unique leads are Booked?", f"SELECT COUNT(*) FROM {D} WHERE status='Booked'"),
    ("Unique leads per city", f"SELECT {CITY}, COUNT(*) FROM {D} GROUP BY 1"),
    ("Unique leads per status", f"SELECT status, COUNT(*) FROM {D} GROUP BY 1"),
    ("Which city has the fewest unique leads? Give only the city name",
     f"SELECT {CITY} FROM {D} GROUP BY 1 ORDER BY COUNT(*) LIMIT 1"),
    ("Average budget by property type, using unique leads",
     f"SELECT property_type, AVG(budget_lakh) FROM {D} GROUP BY 1"),
    ("How many unique leads have no source?", f"SELECT COUNT(*) FROM {D} WHERE source IS NULL"),
    ("Highest budget in lakh", "SELECT MAX(budget_lakh) FROM data"),
    ("Unique leads from Referral in Pune",
     f"SELECT COUNT(*) FROM {D} WHERE source='Referral' AND {CITY}='pune'"),
    ("Unique leads per month of 2026, as month number and count",
     f"SELECT MONTH(CAST(lead_date AS DATE)), COUNT(*) FROM {D} GROUP BY 1"),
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