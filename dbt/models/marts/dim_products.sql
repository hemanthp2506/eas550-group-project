-- Product dimension. Grain: one row per product. `category` is the label to report on:
-- the English name, else the Portuguese key, else 'uncategorized'.
SELECT
    products.product_id,
    products.category_name,
    categories.category_name_english,
    COALESCE(categories.category_name_english, products.category_name, 'uncategorized') AS category,
    products.weight_g,
    products.length_cm,
    products.height_cm,
    products.width_cm
FROM {{ ref('stg_products') }} AS products
LEFT JOIN {{ ref('stg_product_categories') }} AS categories
    ON products.category_name = categories.category_name
