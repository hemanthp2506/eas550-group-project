-- Seller, unit price and unit freight for each product in an order.
SELECT
    order_id::text AS order_id,
    product_id::text AS product_id,
    seller_id::text AS seller_id,
    item_price AS unit_price,
    item_freight_value AS unit_freight
FROM {{ source('olist', 'order_lines') }}
