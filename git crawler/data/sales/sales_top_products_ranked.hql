--sales_top_products_ranked.hql
--description: Identify top N products by revenue per region using window functions
--Dependent table: mart.sales_monthly_revenue
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.top_products_region
SELECT *
FROM (
    SELECT
        region_name,
        category,
        total_revenue,
        RANK() OVER (PARTITION BY region_name ORDER BY total_revenue DESC) AS revenue_rank
    FROM mart.sales_monthly_revenue
) t
WHERE revenue_rank <= 5;
