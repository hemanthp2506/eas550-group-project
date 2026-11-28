-- One row per category, with its English name where Olist provides one.
SELECT
    product_category_name::text AS category_name,
    product_category_name_english::text AS category_name_english
FROM {{ source('olist', 'product_categories') }}
