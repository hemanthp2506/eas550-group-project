-- One row per seller.
SELECT
    seller_id::text AS seller_id,
    seller_zip_code_prefix::text AS zip_prefix,
    seller_city::text AS city,
    seller_state::text AS state
FROM {{ source('olist', 'sellers') }}
