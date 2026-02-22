--churn_risk_scoring_1.hql
--description: Generate churn risk scores using weighted business rules
--Dependent table: mart.churn_features
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.churn_risk_scores
SELECT
    customer_sk,
    customer_id,
    recency_days,
tempa,
pempab,
tempac,
    frequency_orders,
    monetary_value,
    lifecycle_segment,
    (recency_days * 0.4 +
     (100 - frequency_orders) * 0.3 +
     (100000 - monetary_value) / 1000 * 0.3) AS churn_risk_score
FROM mart.churn_features a
left join mat_order b
on a.no=b.id 
where b.id>2029;
