-- Headline numbers for the current selection.
-- Bound parameters: first_day and end_day (purchase dates; the end is exclusive), all_states
-- and states, all_categories and categories (an empty list means all).
-- Canceled and unavailable orders are left out. The fact table has one row per item, so the
-- delivery measures first collapse it to one row per delivered order.
WITH selected_items AS (
    SELECT
        f.order_id,
        f.order_status,
        f.item_price,
        f.purchased_at,
        f.delivered_at,
        f.estimated_delivery_date
    FROM analytics.fct_order_items AS f
    INNER JOIN analytics.dim_customers AS c ON f.customer_id = c.customer_id
    INNER JOIN analytics.dim_products AS p ON f.product_id = p.product_id
    WHERE
        f.order_status NOT IN ('canceled', 'unavailable')
        AND f.purchase_date >= :first_day
        AND f.purchase_date < :end_day
        AND (:all_states OR c.state = any(:states))
        AND (:all_categories OR p.category = any(:categories))
),

delivered_orders AS (
    SELECT
        order_id,
        min(purchased_at) AS purchased_at,
        min(delivered_at) AS delivered_at,
        min(estimated_delivery_date) AS estimated_delivery_date
    FROM selected_items
    WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
    GROUP BY order_id
),

sales AS (
    SELECT
        count(DISTINCT order_id) AS orders,
        count(*) AS units_sold,
        coalesce(sum(item_price), 0) AS item_revenue
    FROM selected_items
),

delivery AS (
    SELECT
        count(*) AS delivered_orders,
        round(avg(extract(EPOCH FROM delivered_at - purchased_at) / 86400), 1) AS avg_days_to_deliver,
        round(100 * avg(CASE WHEN delivered_at::date > estimated_delivery_date THEN 1 ELSE 0 END), 1) AS pct_late
    FROM delivered_orders
)

SELECT
    sales.orders,
    sales.units_sold,
    sales.item_revenue,
    delivery.delivered_orders,
    delivery.avg_days_to_deliver,
    delivery.pct_late
FROM sales
CROSS JOIN delivery;
