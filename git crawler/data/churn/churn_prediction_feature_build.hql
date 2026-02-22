--churn_prediction_feature_build.hql
--description: Build churn modeling features using customer activity, recency, frequency, and monetary metrics
--Dependent table: fact.sales, mart.customer_lifecycle, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.churn_features
SELECT
    c.customer_sk,
    c.customer_id,
    DATEDIFF(CURRENT_DATE, MAX(f.sales_dt)) AS recency_days,
    COUNT(DISTINCT f.order_id) AS frequency_orders,
    SUM(f.total_amount) AS monetary_value,
    l.lifecycle_segment,
    CASE
        WHEN DATEDIFF(CURRENT_DATE, MAX(f.sales_dt)) > 180 THEN 1 ELSE 0
    END AS churn_label
FROM dim.customer_scd2 c
LEFT JOIN fact.sales f
  ON c.customer_sk = f.customer_sk
LEFT JOIN mart.customer_lifecycle l
  ON c.customer_sk = l.customer_sk
WHERE c.is_current = 'Y'
GROUP BY c.customer_sk, c.customer_id, l.lifecycle_segment;
