-- Fact table. Grain: one row per order item (order_id, order_item_id), i.e. one unit sold.
-- Measures: item_price, freight_value and item_total, all per unit and safe to sum.
-- Every join below is many-to-one, so the fact keeps exactly one row per source item
-- (a test checks this): nothing fans out and nothing is counted twice.
-- The seller_id index serves single-seller lookups (see docs/performance_note.md).
{{ config(indexes=[{'columns': ['seller_id']}]) }}

WITH items AS (
    SELECT * FROM {{ ref('stg_order_items') }}
),

lines AS (
    SELECT * FROM {{ ref('stg_order_lines') }}
),

order_sellers AS (
    SELECT * FROM {{ ref('stg_order_sellers') }}
),

orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
)

SELECT
    items.order_id || '-' || items.order_item_id AS order_item_key,
    items.order_id,
    items.order_item_id,
    items.product_id,
    lines.seller_id,
    orders.customer_id,
    orders.purchase_date,
    orders.order_status,
    orders.purchased_at,
    orders.delivered_at,
    orders.estimated_delivery_date,
    order_sellers.shipping_deadline_at,
    lines.unit_price AS item_price,
    lines.unit_freight AS freight_value,
    lines.unit_price + lines.unit_freight AS item_total
FROM items
INNER JOIN lines
    ON
        items.order_id = lines.order_id
        AND items.product_id = lines.product_id
INNER JOIN order_sellers
    ON
        lines.order_id = order_sellers.order_id
        AND lines.seller_id = order_sellers.seller_id
INNER JOIN orders
    ON items.order_id = orders.order_id
