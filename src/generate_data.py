"""Generate reproducible synthetic workforce records; Python standard library only."""
import argparse
import calendar
import csv
import random
from datetime import date, timedelta
from pathlib import Path

START = date(2023, 1, 1)
END = date(2026, 1, 1)  # exclusive
SEED = 42
DEPARTMENTS = ["Operations", "Customer Service", "Finance", "Technology", "HR", "Sales", "Marketing", "Procurement", "Engineering", "Corporate Services"]
LOCATIONS = ["London", "Birmingham", "Manchester", "Leeds", "Bristol", "Glasgow", "Cardiff", "Nottingham"]
GRADES = [("Associate", 30000), ("Specialist", 40000), ("Senior", 52000), ("Manager", 68000), ("Director", 100000)]

def write_csv(folder, name, headers, rows):
    with (folder / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

def generate(folder, population=10000, seed=SEED):
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    months = []
    for year in range(2023, 2026):
        for month in range(1, 13):
            first = date(year, month, 1)
            last = date(year, month, calendar.monthrange(year, month)[1])
            days = [first + timedelta(days=i) for i in range((last-first).days+1)]
            months.append((first, last, [d for d in days if d.weekday()<5]))
    write_csv(folder, "departments", ["department_id","department_name"], enumerate(DEPARTMENTS,1))
    write_csv(folder, "locations", ["location_id","location_name"], enumerate(LOCATIONS,1))
    write_csv(folder, "grades", ["grade_id","grade_name","reference_annual_salary_gbp"], [(i,n,s) for i,(n,s) in enumerate(GRADES,1)])
    write_csv(folder, "months", ["month_start","month_end","weekdays"], [(a,b,len(w)) for a,b,w in months])
    employees, facts = [], []
    for i in range(1,population+1):
        emp = f"E{i:05d}"
        department = rng.choices(range(1,11), [24,14,8,10,5,11,5,6,12,5])[0]
        location = rng.randrange(1,9)
        grade = rng.choices(range(1,6), [38,29,20,11,2])[0]
        gender = rng.choices(["Woman","Man","Non-binary","Not disclosed"], [47,49,2,2])[0]
        fte = rng.choices([1.0,0.8,0.6,0.5],[84,8,5,3])[0]
        if i <= int(population*0.8):
            join = START - timedelta(days=rng.randint(1,365*8))
        else:
            join = START + timedelta(days=rng.randrange((END-START).days))
        # Exit date is first day not employed; no records from the future are invented.
        remaining_days = int(rng.expovariate(0.00030 if department in (1,2) else 0.00021)) + 1
        exit_date = max(join, START) + timedelta(days=remaining_days)
        exit_date = exit_date if exit_date < END else None
        base_salary = round(GRADES[grade-1][1] * rng.uniform(0.87,1.13),2)
        employees.append((emp,department,location,grade,gender,join,exit_date or "",fte,base_salary))
        for first,last,workdays in months:
            if join > last or (exit_date is not None and exit_date < first):
                continue
            active_days = [d for d in workdays if join <= d and (exit_date is None or d < exit_date)]
            scheduled = round(len(active_days)*7.5*fte,2)
            # More absence in winter and operational roles; no demographic-based risk.
            absence_probability = (0.045 if department in (1,2) else 0.028) * (1.45 if first.month in (1,2,12) else 1.0)
            absence_days = sum(rng.random() < absence_probability for _ in active_days)
            absent = round(absence_days*7.5*fte,2)
            joined = int(first <= join <= last)
            left = int(exit_date is not None and first <= exit_date <= last)
            active_eom = int(join <= last and (exit_date is None or exit_date > last))
            salary_annual = round(base_salary * (1.035 ** (first.year-2023)),2)
            # Contractual gross base pay, prorated by employed working days and FTE.
            gross = round(salary_annual / 12 * fte * len(active_days)/len(workdays),2)
            facts.append((emp,first,joined,left,active_eom,fte if active_eom else 0,scheduled,absent,salary_annual,gross))
    write_csv(folder,"employees",["employee_id","department_id","location_id","grade_id","gender_group","hire_date","exit_date","contract_fte","base_annual_salary_gbp"],employees)
    write_csv(folder,"workforce_monthly",["employee_id","month_start","joined","left_company","active_eom","fte_eom","scheduled_hours","absence_hours","annual_fte_salary_gbp","gross_base_pay_gbp"],facts)
    print(f"{len(employees):,} unique employees, {len(facts):,} employee-month rows, {len(months)} months")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"data")
    p.add_argument("--employees",type=int,default=10000)
    p.add_argument("--seed",type=int,default=SEED)
    args=p.parse_args()
    if args.employees<1:
        p.error("--employees must be positive")
    generate(args.output,args.employees,args.seed)
