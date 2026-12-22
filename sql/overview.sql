-- Workforce flow and weighted absence rate by month.
SELECT month_start,
 SUM(active_eom) AS closing_headcount,
 ROUND(SUM(fte_eom),2) AS closing_fte,
 SUM(joined) AS joiners,
 SUM(left_company) AS leavers,
 SUM(active_eom) - SUM(joined) + SUM(left_company) AS opening_headcount,
 ROUND(100.0 * SUM(absence_hours) / NULLIF(SUM(scheduled_hours),0),2) AS absence_rate_pct,
 ROUND(100.0 * SUM(left_company) / NULLIF(SUM(active_eom) - (SUM(joined)-SUM(left_company))/2.0,0),2) AS monthly_attrition_pct,
 ROUND(SUM(gross_base_pay_gbp),2) AS gross_base_pay_gbp
FROM workforce_monthly
GROUP BY month_start
ORDER BY month_start;
