--supply_inventory_snapshot_load.hql
--description: Load daily inventory snapshots and compute stock-on-hand metrics
--Dependent table: raw.inventory, dim.product, dim.warehouse
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE fact.inventory_snapshot PARTITION (snapshot_dt)
SELECT
    p.product_sk,
    w.warehouse_sk,
    i.on_hand_qty,
    i.reserved_qty,
    i.on_hand_qty - i.reserved_qty AS available_qty,
    i.updated_ts,
    DATE(i.updated_ts) AS snapshot_dt
FROM raw.inventory i
JOIN dim.product p
  ON i.product_id = p.product_id
JOIN dim.warehouse w
  ON i.warehouse_id = w.warehouse_id;
