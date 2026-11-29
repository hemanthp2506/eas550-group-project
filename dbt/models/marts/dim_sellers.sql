-- Seller dimension. Grain: one row per seller.
SELECT
    seller_id,
    zip_prefix,
    city,
    state
FROM {{ ref('stg_sellers') }}
