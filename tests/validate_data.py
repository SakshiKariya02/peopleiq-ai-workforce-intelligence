"""Import every CSV into SQLite and validate keys, dates and workforce flows."""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys=ON")
db.executescript((ROOT/"sql/schema.sql").read_text())
for table in ["departments","locations","grades","months","employees","workforce_monthly"]:
    with (ROOT/"data"/f"{table}.csv").open(newline="",encoding="utf-8") as f:
        rows=csv.reader(f)
        header=next(rows)
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in header)})",
                       ([None if cell=="" else cell for cell in row] for row in rows))
    print(table,db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
assert not db.execute("PRAGMA foreign_key_check").fetchall()
assert db.execute("SELECT COUNT(*) FROM months").fetchone()[0]==36
assert db.execute("SELECT COUNT(*) FROM workforce_monthly w JOIN employees e USING(employee_id) JOIN months m USING(month_start) WHERE w.active_eom != CASE WHEN e.hire_date<=m.month_end AND (e.exit_date IS NULL OR e.exit_date>m.month_end) THEN 1 ELSE 0 END OR (w.active_eom=0 AND w.fte_eom!=0) OR (w.active_eom=1 AND w.fte_eom!=e.contract_fte)").fetchone()[0]==0
rows=db.execute((ROOT/"sql/overview.sql").read_text()).fetchall()
previous=db.execute("SELECT COUNT(*) FROM employees WHERE hire_date<'2023-01-01' AND (exit_date IS NULL OR exit_date>='2023-01-01')").fetchone()[0]
for month, closing, fte, joins, leaves, opening, absence, attrition,pay in rows:
    assert opening==previous,(month,opening,previous)
    assert 0<=absence<=100
    previous=closing
print("First month:",rows[0])
print("Final month:",rows[-1])
print("PASS: schema constraints, foreign keys, headcount reconciliation, active/FTE flags and absence checks")
