-- Business rule: a seller's shipping deadline can't come before the order was placed.
SELECT
    order_item_key,
    purchased_at,
    shipping_deadline_at
FROM {{ ref('fct_order_items') }}
WHERE shipping_deadline_at < purchased_at
