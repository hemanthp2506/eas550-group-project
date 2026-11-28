-- One row per unit sold; (order_id, order_item_id) is the key.
SELECT
    order_id::text AS order_id,
    order_item_id::integer AS order_item_id,
    product_id::text AS product_id
FROM {{ source('olist', 'order_items') }}
