--sales_fact_incremental_load.hql
--description: Incremental load of sales fact table with deduplication, surrogate keys, and watermarking
--Dependent table: raw.orders, dim.customer_scd2, dim.product, audit.ingestion_watermark
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE fact.sales PARTITION (sales_dt)
SELECT
    o.order_id,
    c.customer_sk,
    p.product_sk,
    o.quantity,
    o.unit_price,
    o.quantity * o.unit_price AS total_amount,
    o.order_status,
    o.updated_ts,
    DATE(o.order_date) AS sales_dt
FROM (
    SELECT * FROM (
        SELECT *,
               ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_ts DESC) rn
        FROM raw.orders
    ) t WHERE rn = 1
) o
JOIN dim.customer_scd2 c
  ON o.customer_id = c.customer_id AND c.is_current = 'Y'
JOIN dim.product p
  ON o.product_id = p.product_id
JOIN audit.ingestion_watermark w
  ON o.updated_ts > w.last_processed_ts
WHERE w.table_name = 'fact.sales';
