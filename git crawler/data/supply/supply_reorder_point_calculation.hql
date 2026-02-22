--supply_reorder_point_calculation.hql
--description: Calculate dynamic reorder points using lead time and demand variability
--Dependent table: mart.stockout_risk, dim.product
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.reorder_points
SELECT
    product_sk,
    warehouse_sk,
    AVG(avg_daily_sales_7d) AS avg_daily_demand,
    STDDEV(avg_daily_sales_7d) AS demand_stddev,
    7 AS lead_time_days,
    (AVG(avg_daily_sales_7d) * 7) +
    (1.65 * STDDEV(avg_daily_sales_7d) * SQRT(7)) AS reorder_point
FROM mart.stockout_risk
GROUP BY product_sk, warehouse_sk;
