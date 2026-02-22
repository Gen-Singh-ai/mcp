--churn_high_risk_customers_ranked.hql
--description: Rank customers by churn risk score and classify priority buckets
--Dependent table: mart.churn_risk_scores
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.high_risk_churn_customers
SELECT *
FROM (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY churn_risk_score DESC) AS risk_quartile,
        ROW_NUMBER() OVER (ORDER BY churn_risk_score DESC) AS overall_rank
    FROM mart.churn_risk_scores
) t
WHERE risk_quartile = 1;
