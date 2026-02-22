--supply_backorder_impact_analysis.hql
--description: Quantify revenue impact of backorders using inventory and sales correlation
--Dependent table: fact.inventory_snapshot, fact.sales
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.backorder_impact
SELECT
    i.product_sk,
    i.warehouse_sk,
    i.snapshot_dt,
    COUNT(DISTINCT f.order_id) AS lost_orders,
    SUM(f.total_amount) AS lost_revenue
FROM fact.inventory_snapshot i
LEFT JOIN fact.sales f
  ON i.product_sk = f.product_sk
 AND i.snapshot_dt = f.sales_dt
WHERE i.available_qty = 0
GROUP BY i.product_sk, i.warehouse_sk, i.snapshot_dt;
