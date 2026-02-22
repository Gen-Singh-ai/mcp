--customer_inactive_accounts_detection.hql
--description: Detect inactive customers with no transactions in last 12 months
--Dependent table: fact.sales, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE quality.customer_inactive
SELECT
    c.customer_sk,
    c.customer_id,
    MAX(f.sales_dt) AS last_activity_date,
    DATEDIFF(CURRENT_DATE, MAX(f.sales_dt)) AS inactivity_days
FROM dim.customer_scd2 c
LEFT JOIN fact.sales f
  ON c.customer_sk = f.customer_sk
WHERE c.is_current = 'Y'
GROUP BY c.customer_sk, c.customer_id
HAVING MAX(f.sales_dt) IS NULL OR DATEDIFF(CURRENT_DATE, MAX(f.sales_dt)) > 365;
