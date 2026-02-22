--sales_monthly_revenue_rollup.hql
--description: Generate monthly revenue aggregates by product and region
--Dependent table: fact.sales, dim.customer_scd2, dim.region
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.sales_monthly_revenue
SELECT
    year(sales_dt) AS sales_year,
    month(sales_dt) AS sales_month,
    r.region_name,
    p.category,
    SUM(f.total_amount) AS total_revenue,
    COUNT(DISTINCT f.order_id) AS total_orders,
    SUM(f.quantity) AS total_units
FROM fact.sales f
JOIN dim.customer_scd2 c
  ON f.customer_sk = c.customer_sk AND c.is_current = 'Y'
JOIN dim.region r
  ON c.region_id = r.region_id
JOIN dim.product p
  ON f.product_sk = p.product_sk
GROUP BY year(sales_dt), month(sales_dt), r.region_name, p.category;
