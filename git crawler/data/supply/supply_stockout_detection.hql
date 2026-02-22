--supply_stockout_detection.hql
--description: Detect stockout conditions and rank severity by lost sales risk
--Dependent table: fact.inventory_snapshot, fact.sales
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.stockout_risk
SELECT
    i.product_sk,
    i.warehouse_sk,
    i.snapshot_dt,
    i.available_qty,
    AVG(f.quantity) OVER (
        PARTITION BY i.product_sk, i.warehouse_sk
        ORDER BY i.snapshot_dt
        ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
    ) AS avg_daily_sales_7d,
    CASE
        WHEN i.available_qty = 0 THEN 'CRITICAL'
        WHEN i.available_qty < 10 THEN 'HIGH'
        WHEN i.available_qty < 50 THEN 'MEDIUM'
        ELSE 'LOW'
    END AS stockout_risk_level
FROM fact.inventory_snapshot i
LEFT JOIN fact.sales f
  ON i.product_sk = f.product_sk
 AND i.snapshot_dt = f.sales_dt;
