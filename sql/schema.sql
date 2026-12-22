-- Portable relational schema: PostgreSQL and SQLite.
CREATE TABLE departments (
 department_id INTEGER PRIMARY KEY,
 department_name VARCHAR(80) NOT NULL UNIQUE
);
CREATE TABLE locations (
 location_id INTEGER PRIMARY KEY,
 location_name VARCHAR(80) NOT NULL UNIQUE
);
CREATE TABLE grades (
 grade_id INTEGER PRIMARY KEY,
 grade_name VARCHAR(40) NOT NULL UNIQUE,
 reference_annual_salary_gbp DECIMAL(12,2) NOT NULL CHECK(reference_annual_salary_gbp > 0)
);
CREATE TABLE months (
 month_start DATE PRIMARY KEY,
 month_end DATE NOT NULL,
 weekdays INTEGER NOT NULL CHECK(weekdays BETWEEN 20 AND 23)
);
CREATE TABLE employees (
 employee_id VARCHAR(12) PRIMARY KEY,
 department_id INTEGER NOT NULL REFERENCES departments(department_id),
 location_id INTEGER NOT NULL REFERENCES locations(location_id),
 grade_id INTEGER NOT NULL REFERENCES grades(grade_id),
 gender_group VARCHAR(20) NOT NULL,
 hire_date DATE NOT NULL,
 exit_date DATE,
 contract_fte DECIMAL(3,2) NOT NULL CHECK(contract_fte > 0 AND contract_fte <= 1),
 base_annual_salary_gbp DECIMAL(12,2) NOT NULL CHECK(base_annual_salary_gbp > 0),
 CHECK(exit_date IS NULL OR exit_date > hire_date)
);
CREATE TABLE workforce_monthly (
 employee_id VARCHAR(12) NOT NULL REFERENCES employees(employee_id),
 month_start DATE NOT NULL REFERENCES months(month_start),
 joined INTEGER NOT NULL CHECK(joined IN (0,1)),
 left_company INTEGER NOT NULL CHECK(left_company IN (0,1)),
 active_eom INTEGER NOT NULL CHECK(active_eom IN (0,1)),
 fte_eom DECIMAL(3,2) NOT NULL CHECK(fte_eom BETWEEN 0 AND 1),
 scheduled_hours DECIMAL(9,2) NOT NULL CHECK(scheduled_hours >= 0),
 absence_hours DECIMAL(9,2) NOT NULL CHECK(absence_hours >= 0 AND absence_hours <= scheduled_hours),
 annual_fte_salary_gbp DECIMAL(12,2) NOT NULL CHECK(annual_fte_salary_gbp > 0),
 gross_base_pay_gbp DECIMAL(12,2) NOT NULL CHECK(gross_base_pay_gbp >= 0),
 PRIMARY KEY(employee_id,month_start)
);
CREATE INDEX idx_workforce_month ON workforce_monthly(month_start);
