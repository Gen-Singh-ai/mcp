--sales_yoy_growth_analysis.hql
--description: Calculate year-over-year growth metrics by product category
--Dependent table: mart.sales_monthly_revenue
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.sales_yoy_growth
SELECT
    curr.category,
    curr.sales_year,
    curr.sales_month,
    curr.total_revenue,
    prev.total_revenue AS prev_year_revenue,
    ((curr.total_revenue - prev.total_revenue) / prev.total_revenue) * 100 AS yoy_growth_pct
FROM mart.sales_monthly_revenue curr
LEFT JOIN mart.sales_monthly_revenue prev
  ON curr.category = prev.category
 AND curr.sales_month = prev.sales_month
 AND curr.sales_year = prev.sales_year + 1;
