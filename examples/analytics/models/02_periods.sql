-- Reporting periods: calendar months from January to November 2026.
-- Each indicator is measured "as at" the last day of the month.
CREATE OR REPLACE TABLE period AS
SELECT strftime(month_start, '%Y-%m') AS period,
       month_start,
       CAST(month_start + INTERVAL 1 MONTH - INTERVAL 1 DAY AS DATE) AS month_end
FROM (SELECT CAST(range AS DATE) AS month_start
      FROM range(DATE '2026-01-01', DATE '2026-12-01', INTERVAL 1 MONTH));
