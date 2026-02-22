--customer_lifecycle_segmentation.hql
--description: Classify customers into lifecycle stages based on activity and spend behavior
--Dependent table: fact.sales, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.customer_lifecycle
SELECT
    c.customer_sk,
    c.customer_id,
    CASE
        WHEN SUM(f.total_amount) >= 100000 THEN 'PLATINUM'
        WHEN SUM(f.total_amount) BETWEEN 50000 AND 99999 THEN 'GOLD'
        WHEN SUM(f.total_amount) BETWEEN 10000 AND 49999 THEN 'SILVER'
        ELSE 'BRONZE'
    END AS lifecycle_segment,
    COUNT(DISTINCT f.order_id) AS total_orders,
    MAX(f.sales_dt) AS last_purchase_date
FROM dim.customer_scd2 c
LEFT JOIN fact.sales f
  ON c.customer_sk = f.customer_sk
WHERE c.is_current = 'Y'
GROUP BY c.customer_sk, c.customer_id;
