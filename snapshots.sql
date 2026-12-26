-- December 2024 is a baseline for January movements, not a reporting month.
WITH RECURSIVE calendar(month) AS (
 VALUES('2024-12')
 UNION ALL SELECT strftime('%Y-%m',month||'-01','+1 month') FROM calendar WHERE month<'2025-12'
), active AS (
 SELECT c.month, e.employee, d.dept, a.fte
 FROM calendar c JOIN appointments a
   ON a.start <= date(c.month||'-01','+1 month','-1 day')
  AND (a.end IS NULL OR a.end > date(c.month||'-01','+1 month','-1 day'))
 JOIN employees e ON e.employee=a.employee
 JOIN departments d ON d.dept=a.dept
)
INSERT INTO snapshots
SELECT month, employee, dept, fte,
 CASE WHEN lag(month) OVER w = strftime('%Y-%m',month||'-01','-1 month')
 THEN lag(dept) OVER w END
FROM active WINDOW w AS (PARTITION BY employee ORDER BY month);
