--customer_golden_record_resolution.hql
--description: Resolve multiple customer records into a golden record using survivorship rules
--Dependent table: stg.customer_standardized, ods.customer_golden
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE ods.customer_golden
SELECT
    customer_id,
    MAX_BY(first_name, updated_ts) AS first_name,
    MAX_BY(last_name, updated_ts) AS last_name,
    MAX_BY(email, updated_ts) AS email,
    MAX_BY(phone, updated_ts) AS phone,
    MAX_BY(address, updated_ts) AS address,
    MAX_BY(city, updated_ts) AS city,
    MAX_BY(state, updated_ts) AS state,
    MAX_BY(country, updated_ts) AS country,
    MAX(updated_ts) AS last_updated_ts
FROM stg.customer_standardized
GROUP BY customer_id;
