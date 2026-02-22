--churn_cohort_retention_analysis.hql
--description: Perform cohort-based churn and retention analysis using window functions
--Dependent table: fact.sales, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.churn_cohort_retention
SELECT
    cohort_month,
    activity_month,
    COUNT(DISTINCT customer_sk) AS active_customers,
    FIRST_VALUE(COUNT(DISTINCT customer_sk)) OVER (
        PARTITION BY cohort_month ORDER BY activity_month
    ) AS cohort_size,
    COUNT(DISTINCT customer_sk) / FIRST_VALUE(COUNT(DISTINCT customer_sk)) OVER (
        PARTITION BY cohort_month ORDER BY activity_month
    ) AS retention_rate
FROM (
    SELECT
        c.customer_sk,
        TRUNC(MIN(f.sales_dt), 'MM') AS cohort_month,
        TRUNC(f.sales_dt, 'MM') AS activity_month
    FROM dim.customer_scd2 c
    JOIN fact.sales f
      ON c.customer_sk = f.customer_sk
    WHERE c.is_current = 'Y'
    GROUP BY c.customer_sk, TRUNC(f.sales_dt, 'MM')
) t
GROUP BY cohort_month, activity_month;
