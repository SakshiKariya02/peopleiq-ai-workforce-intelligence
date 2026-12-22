
CREATE OR REPLACE VIEW vw_workforce_reporting AS

SELECT
    w.month_start,
    d.department_name,
    l.location_name,
    g.grade_name,

    SUM(w.active_eom) AS closing_headcount,
    SUM(w.fte_eom) AS closing_fte,
    SUM(w.joined) AS joiners,
    SUM(w.left_company) AS leavers,

    SUM(w.active_eom)
        - SUM(w.joined)
        + SUM(w.left_company) AS opening_headcount,

    SUM(w.scheduled_hours) AS scheduled_hours,
    SUM(w.absence_hours) AS absence_hours,
    SUM(w.gross_base_pay_gbp) AS gross_base_pay_gbp

FROM workforce_monthly w

JOIN employees e
    ON w.employee_id = e.employee_id

JOIN departments d
    ON e.department_id = d.department_id

JOIN locations l
    ON e.location_id = l.location_id

JOIN grades g
    ON e.grade_id = g.grade_id

GROUP BY
    w.month_start,
    d.department_name,
    l.location_name,
    g.grade_name;
