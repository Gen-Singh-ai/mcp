--payments_customer_risk_scoring.hql
--description: Generate payment fraud and risk scores using behavioral and transaction signals
--Dependent table: fact.payments, dim.customer_scd2
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.payment_risk_scores
SELECT
    c.customer_sk,
    c.customer_id,
    COUNT(CASE WHEN p.status <> 'SUCCESS' THEN 1 END) AS failed_txn_count,
    SUM(CASE WHEN p.status <> 'SUCCESS' THEN p.amount_usd ELSE 0 END) AS failed_txn_amount,
    COUNT(DISTINCT p.payment_method) AS payment_method_count,
    MAX(p.payment_dt) AS last_payment_date,
    (COUNT(CASE WHEN p.status <> 'SUCCESS' THEN 1 END) * 0.5 +
     COUNT(DISTINCT p.payment_method) * 0.3 +
     (DATEDIFF(CURRENT_DATE, MAX(p.payment_dt)) / 10) * 0.2) AS payment_risk_score
FROM dim.customer_scd2 c
LEFT JOIN fact.payments p
  ON c.customer_sk = p.customer_sk
WHERE c.is_current = 'Y'
GROUP BY c.customer_sk, c.customer_id;
