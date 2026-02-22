--payments_revenue_reconciliation.hql
--description: Reconcile payment settlements against sales revenue with mismatch detection
--Dependent table: fact.sales, fact.payments
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.revenue_reconciliation
SELECT
    s.order_id,
    SUM(s.total_amount) AS sales_amount,
    SUM(p.amount_usd) AS payment_amount,
    SUM(s.total_amount) - SUM(p.amount_usd) AS amount_diff,
    CASE
        WHEN ABS(SUM(s.total_amount) - SUM(p.amount_usd)) > 1 THEN 'MISMATCH'
        ELSE 'MATCH'
    END AS reconciliation_status
FROM fact.sales s
LEFT JOIN fact.payments p
  ON s.order_id = p.order_id
GROUP BY s.order_id;
