--payments_chargeback_rate_monitoring.hql
--description: Monitor chargeback rates and flag merchants breaching risk thresholds
--Dependent table: fact.payments, dim.merchant
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.chargeback_monitoring
SELECT
    m.merchant_sk,
    m.merchant_name,
    COUNT(p.payment_id) AS total_payments,
    SUM(CASE WHEN p.status = 'CHARGEBACK' THEN 1 ELSE 0 END) AS chargeback_count,
    SUM(CASE WHEN p.status = 'CHARGEBACK' THEN p.amount_usd ELSE 0 END) AS chargeback_amount,
    SUM(CASE WHEN p.status = 'CHARGEBACK' THEN 1 ELSE 0 END) / COUNT(*) AS chargeback_rate,
    CASE
        WHEN SUM(CASE WHEN p.status = 'CHARGEBACK' THEN 1 ELSE 0 END) / COUNT(*) > 0.02 THEN 'HIGH_RISK'
        WHEN SUM(CASE WHEN p.status = 'CHARGEBACK' THEN 1 ELSE 0 END) / COUNT(*) > 0.01 THEN 'MEDIUM_RISK'
        ELSE 'LOW_RISK'
    END AS risk_level
FROM fact.payments p
JOIN dim.merchant m
  ON p.merchant_id = m.merchant_id
GROUP BY m.merchant_sk, m.merchant_name;
