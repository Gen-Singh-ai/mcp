--customer_duplicate_detection.hql
--description: Identify potential duplicate customers using fuzzy matching and ranking logic
--Dependent table: ods.customer_golden
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE quality.customer_duplicates
SELECT *
FROM (
    SELECT
        c1.customer_id AS customer_id_1,
        c2.customer_id AS customer_id_2,
        levenshtein(c1.email, c2.email) AS email_distance,
        levenshtein(c1.phone, c2.phone) AS phone_distance,
        ROW_NUMBER() OVER (
            PARTITION BY c1.customer_id
            ORDER BY levenshtein(c1.email, c2.email) ASC
        ) rn
    FROM ods.customer_golden c1
    JOIN ods.customer_golden c2
      ON c1.customer_id <> c2.customer_id
     AND c1.last_name = c2.last_name
) t
WHERE rn = 1 AND email_distance < 3;
