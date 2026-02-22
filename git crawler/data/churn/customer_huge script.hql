--churn_huge script.hql
--description: test huge
--Dependent table: ods.customer_golden
--author: Abhi
--Version date: 2026-01-25

-- Huge single query (>4k tokens)
WITH regional_sales AS (
    SELECT region_id, SUM(sales_amount) AS total_sales, COUNT(*) AS num_sales
    FROM sales
    WHERE sale_date >= '2025-01-01'
    GROUP BY region_id
),
top_customers AS (
    SELECT customer_id, SUM(sales_amount) AS customer_sales, COUNT(*) AS num_orders
    FROM sales
    WHERE sale_date >= '2025-01-01'
    GROUP BY customer_id
    HAVING SUM(sales_amount) > 10000
),
customer_region AS (
    SELECT c.customer_id, c.name, r.region_name
    FROM customers c
    JOIN regions r ON c.region_id = r.region_id
),
monthly_sales AS (
    SELECT customer_id, MONTH(sale_date) AS month, SUM(sales_amount) AS monthly_total, COUNT(*) AS monthly_orders
    FROM sales
    GROUP BY customer_id, MONTH(sale_date)
),
loyal_customers AS (
    SELECT customer_id
    FROM monthly_sales
    WHERE monthly_total > 5000
),
product_sales AS (
    SELECT product_id, SUM(sales_amount) AS total_sales, COUNT(*) AS total_orders
    FROM sales
    GROUP BY product_id
),
high_value_products AS (
    SELECT product_id
    FROM product_sales
    WHERE total_sales > 100000
),
customer_product_sales AS (
    SELECT s.customer_id, s.product_id, SUM(s.sales_amount) AS total_sales, COUNT(*) AS num_sales
    FROM sales s
    JOIN high_value_products p ON s.product_id = p.product_id
    GROUP BY s.customer_id, s.product_id
),
customer_region_sales AS (
    SELECT cr.customer_id, cr.region_name, SUM(s.sales_amount) AS regional_sales, COUNT(*) AS regional_orders
    FROM customers cr
    JOIN sales s ON cr.customer_id = s.customer_id
    GROUP BY cr.customer_id, cr.region_name
),
top_region_customers AS (
    SELECT cr.customer_id, cr.region_name
    FROM customer_region_sales cr
    WHERE cr.regional_sales > 50000
),
-- Repeated subqueries to blow up token count
repeat_block_1 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales_1, COUNT(*) AS orders_1
    FROM sales
    GROUP BY customer_id
),
repeat_block_2 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales_2, COUNT(*) AS orders_2
    FROM sales
    GROUP BY customer_id
),
repeat_block_3 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales_3, COUNT(*) AS orders_3
    FROM sales
    GROUP BY customer_id
),
repeat_block_4 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales_4, COUNT(*) AS orders_4
    FROM sales
    GROUP BY customer_id
),
repeat_block_5 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales_5, COUNT(*) AS orders_5
    FROM sales
    GROUP BY customer_id
)
SELECT trc.region_name, tc.customer_id, tc.customer_sales, cps.total_sales AS product_sales,
       rb1.total_sales_1, rb2.total_sales_2, rb3.total_sales_3, rb4.total_sales_4, rb5.total_sales_5
FROM top_customers tc
JOIN top_region_customers trc ON tc.customer_id = trc.customer_id
JOIN customer_product_sales cps ON tc.customer_id = cps.customer_id
JOIN repeat_block_1 rb1 ON tc.customer_id = rb1.customer_id
JOIN repeat_block_2 rb2 ON tc.customer_id = rb2.customer_id
JOIN repeat_block_3 rb3 ON tc.customer_id = rb3.customer_id
JOIN repeat_block_4 rb4 ON tc.customer_id = rb4.customer_id
JOIN repeat_block_5 rb5 ON tc.customer_id = rb5.customer_id
ORDER BY trc.region_name, cps.total_sales DESC;
-- --------------------------
-- Query 1: Huge Sales Summary (>5k tokens)
-- --------------------------
WITH regional_sales AS (
    SELECT region_id, SUM(sales_amount) AS total_sales
    FROM sales
    WHERE sale_date >= '2025-01-01'
    GROUP BY region_id
),
top_customers AS (
    SELECT customer_id, SUM(sales_amount) AS customer_sales
    FROM sales
    WHERE sale_date >= '2025-01-01'
    GROUP BY customer_id
    HAVING SUM(sales_amount) > 10000
),
customer_region AS (
    SELECT c.customer_id, c.name, r.region_name
    FROM customers c
    JOIN regions r ON c.region_id = r.region_id
),
monthly_sales AS (
    SELECT customer_id, MONTH(sale_date) AS month, SUM(sales_amount) AS monthly_total
    FROM sales
    GROUP BY customer_id, MONTH(sale_date)
),
loyal_customers AS (
    SELECT customer_id
    FROM monthly_sales
    WHERE monthly_total > 5000
),
product_sales AS (
    SELECT product_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY product_id
),
high_value_products AS (
    SELECT product_id
    FROM product_sales
    WHERE total_sales > 100000
),
customer_product_sales AS (
    SELECT s.customer_id, s.product_id, SUM(s.sales_amount) AS total_sales
    FROM sales s
    JOIN high_value_products p ON s.product_id = p.product_id
    GROUP BY s.customer_id, s.product_id
),
customer_region_sales AS (
    SELECT cr.customer_id, cr.region_name, SUM(s.sales_amount) AS regional_sales
    FROM customers cr
    JOIN sales s ON cr.customer_id = s.customer_id
    GROUP BY cr.customer_id, cr.region_name
),
top_region_customers AS (
    SELECT cr.customer_id, cr.region_name
    FROM customer_region_sales cr
    WHERE cr.regional_sales > 50000
)
SELECT trc.region_name, tc.customer_id, tc.customer_sales, cps.total_sales AS product_sales
FROM top_customers tc
JOIN top_region_customers trc ON tc.customer_id = trc.customer_id
JOIN customer_product_sales cps ON tc.customer_id = cps.customer_id
ORDER BY trc.region_name, cps.total_sales DESC;

-- Repeat subqueries multiple times to exceed 5k tokens
WITH repeat_block AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY customer_id
),
repeat_block2 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY customer_id
),
repeat_block3 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY customer_id
),
repeat_block4 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY customer_id
),
repeat_block5 AS (
    SELECT customer_id, SUM(sales_amount) AS total_sales
    FROM sales
    GROUP BY customer_id
)
SELECT rb.customer_id, rb.total_sales
FROM repeat_block rb
JOIN repeat_block2 rb2 ON rb.customer_id = rb2.customer_id
JOIN repeat_block3 rb3 ON rb.customer_id = rb3.customer_id
JOIN repeat_block4 rb4 ON rb.customer_id = rb4.customer_id
JOIN repeat_block5 rb5 ON rb.customer_id = rb5.customer_id;

-- --------------------------
-- Query 2: Huge Inventory Analysis (>5k tokens)
-- --------------------------
WITH low_stock AS (
    SELECT product_id, product_name, warehouse_id, quantity
    FROM inventory
    WHERE quantity < 50
),
warehouse_capacity AS (
    SELECT warehouse_id, MAX(capacity) AS max_capacity
    FROM warehouses
    GROUP BY warehouse_id
),
product_warehouse AS (
    SELECT ls.product_id, ls.warehouse_id, wc.max_capacity, ls.quantity
    FROM low_stock ls
    JOIN warehouse_capacity wc ON ls.warehouse_id = wc.warehouse_id
),
inventory_trends AS (
    SELECT iw.product_id, MONTH(stock_date) AS month, SUM(quantity) AS monthly_quantity
    FROM inventory_history iw
    GROUP BY iw.product_id, MONTH(stock_date)
),
high_demand_products AS (
    SELECT product_id
    FROM inventory_trends
    WHERE monthly_quantity > 1000
),
product_details AS (
    SELECT p.product_id, p.product_name, p.category_id
    FROM products p
),
category_stock AS (
    SELECT pd.category_id, SUM(iw.quantity) AS category_quantity
    FROM product_details pd
    JOIN inventory iw ON pd.product_id = iw.product_id
    GROUP BY pd.category_id
),
category_threshold AS (
    SELECT category_id
    FROM category_stock
    WHERE category_quantity > 5000
),
final_inventory AS (
    SELECT pw.product_id, pw.warehouse_id, pw.quantity, pd.category_id
    FROM product_warehouse pw
    JOIN product_details pd ON pw.product_id = pd.product_id
    WHERE pd.category_id IN (SELECT category_id FROM category_threshold)
)
SELECT fi.product_id, fi.warehouse_id, fi.quantity, fi.category_id
FROM final_inventory fi
ORDER BY fi.quantity ASC;


