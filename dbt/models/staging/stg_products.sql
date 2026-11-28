-- One row per product (category key in Portuguese, as in the source).
SELECT
    product_id::text AS product_id,
    product_category_name::text AS category_name,
    product_weight_g AS weight_g,
    product_length_cm AS length_cm,
    product_height_cm AS height_cm,
    product_width_cm AS width_cm
FROM {{ source('olist', 'products') }}
