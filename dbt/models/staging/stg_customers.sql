-- One row per customer record. Olist creates a new customer_id for every order, so
-- customer_unique_id is the one that identifies the person.
SELECT
    customer_id::text AS customer_id,
    customer_unique_id::text AS customer_unique_id,
    customer_zip_code_prefix::text AS zip_prefix,
    customer_city::text AS city,
    customer_state::text AS state
FROM {{ source('olist', 'order_customers') }}
