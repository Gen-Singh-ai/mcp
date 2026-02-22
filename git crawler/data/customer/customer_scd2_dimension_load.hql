--customer_scd2_dimension_load.hql
--description: Maintain Slowly Changing Dimension Type 2 for customer dimension with change detection
--Dependent table: stg.customer_dedup, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE dim.customer_scd2
SELECT
    c.customer_sk,
    c.customer_id,
    c.first_name,
    c.last_name,
    c.email,
    c.phone,
    c.address,
    c.city,
    c.state,
    c.country,
    CURRENT_DATE AS effective_start_date,
    DATE('9999-12-31') AS effective_end_date,
    'Y' AS is_current
FROM stg.customer_dedup c
LEFT JOIN dim.customer_scd2 d
  ON c.customer_id = d.customer_id AND d.is_current = 'Y'
WHERE d.customer_id IS NULL

UNION ALL

SELECT
    d.customer_sk,
    d.customer_id,
    d.first_name,
    d.last_name,
    d.email,
    d.phone,
    d.address,
    d.city,
    d.state,
    d.country,
    d.effective_start_date,
    DATE_SUB(CURRENT_DATE,1) AS effective_end_date,
    'N' AS is_current
FROM dim.customer_scd2 d
JOIN stg.customer_dedup c
  ON d.customer_id = c.customer_id AND d.is_current = 'Y'
WHERE (
      d.first_name <> c.first_name OR
      d.last_name <> c.last_name OR
      d.email <> c.email OR
      d.phone <> c.phone OR
      d.address <> c.address OR
      d.city <> c.city OR
      d.state <> c.state OR
      d.country <> c.country
);
