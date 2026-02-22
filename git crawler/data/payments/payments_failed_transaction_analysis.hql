--payments_failed_transaction_analysis.hql
--description: Analyze failed payments and rank root causes by impact
--Dependent table: fact.payments
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.failed_payment_analysis
SELECT
    payment_method,
    status,
    COUNT(*) AS failed_txns,
    SUM(amount_usd) AS failed_amount,
    RANK() OVER (ORDER BY SUM(amount_usd) DESC) AS impact_rank
FROM fact.payments
WHERE status <> 'SUCCESS'
GROUP BY payment_method, status;
