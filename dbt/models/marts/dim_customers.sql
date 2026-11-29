-- Customer dimension. Grain: one row per customer record, which Olist creates for every
-- order. Count distinct customer_unique_id to count people.
SELECT
    customer_id,
    customer_unique_id,
    zip_prefix,
    city,
    state
FROM {{ ref('stg_customers') }}
