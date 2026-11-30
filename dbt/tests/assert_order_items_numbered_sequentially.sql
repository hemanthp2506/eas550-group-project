-- Business rule: the items of an order are numbered 1, 2, ..., n with no gaps.
SELECT
    order_id,
    COUNT(*) AS items,
    MIN(order_item_id) AS lowest_number,
    MAX(order_item_id) AS highest_number
FROM {{ ref('fct_order_items') }}
GROUP BY order_id
HAVING MIN(order_item_id) <> 1 OR MAX(order_item_id) <> COUNT(*)
