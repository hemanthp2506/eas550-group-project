-- The shipping deadline for each seller in an order.
SELECT
    order_id::text AS order_id,
    seller_id::text AS seller_id,
    shipping_limit_date AS shipping_deadline_at
FROM {{ source('olist', 'order_sellers') }}
