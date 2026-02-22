--churn_reactivation_detection.hql
--description: Detect churned customers who later reactivated using window functions
--Dependent table: fact.sales, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.churn_reactivation
SELECT
    customer_sk,
    customer_id,
    churn_date,
    reactivation_date,
    DATEDIFF(reactivation_date, churn_date) AS dormant_days
FROM (
    SELECT
        customer_sk,
        customer_id,
        sales_dt,
        LEAD(sales_dt) OVER (PARTITION BY customer_sk ORDER BY sales_dt) AS next_sales_dt,
        CASE
            WHEN DATEDIFF(LEAD(sales_dt) OVER (PARTITION BY customer_sk ORDER BY sales_dt), sales_dt) > 180
            THEN sales_dt
        END AS churn_date,
        CASE
            WHEN DATEDIFF(LEAD(sales_dt) OVER (PARTITION BY customer_sk ORDER BY sales_dt), sales_dt) > 180
            THEN LEAD(sales_dt) OVER (PARTITION BY customer_sk ORDER BY sales_dt)
        END AS reactivation_date
    FROM (
        SELECT DISTINCT
            c.customer_sk,
            c.customer_id,
            f.sales_dt
        FROM dim.customer_scd2 c
        JOIN fact.sales f
          ON c.customer_sk = f.customer_sk
        WHERE c.is_current = 'Y'
    ) x
) y
WHERE churn_date IS NOT NULL;
