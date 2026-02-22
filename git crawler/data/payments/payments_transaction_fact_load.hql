--payments_transaction_fact_load.hql
--description: Load payment transactions fact with deduplication, late arrival handling, and currency normalization
--Dependent table: raw.payments, dim.customer_scd2, dim.currency_rates
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE fact.payments PARTITION (payment_dt)
SELECT
    p.payment_id,
    c.customer_sk,
    p.order_id,
    p.payment_method,
    p.status,
    p.amount * r.exchange_rate AS amount_usd,
    p.currency,
    p.updated_ts,
    DATE(p.payment_ts) AS payment_dt
FROM (
    SELECT * FROM (
        SELECT *,
               ROW_NUMBER() OVER (PARTITION BY payment_id ORDER BY updated_ts DESC) rn
        FROM raw.payments
    ) t WHERE rn = 1
) p
JOIN dim.customer_scd2 c
  ON p.customer_id = c.customer_id AND c.is_current = 'Y'
JOIN dim.currency_rates r
  ON p.currency = r.currency_code AND r.is_current = 'Y';
