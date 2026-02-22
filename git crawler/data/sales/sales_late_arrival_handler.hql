--sales_late_arrival_handler.hql
--description: Reprocess late-arriving sales records and impacted partitions
--Dependent table: raw.orders, audit.late_arrivals, fact.sales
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
FROM raw.orders o
JOIN audit.late_arrivals l
  ON o.order_id = l.business_key
JOIN dim.customer_scd2 c
  ON o.customer_id = c.customer_id AND c.is_current = 'Y'
JOIN dim.product p
  ON o.product_id = p.product_id
WHERE l.entity_name = 'SALES';
