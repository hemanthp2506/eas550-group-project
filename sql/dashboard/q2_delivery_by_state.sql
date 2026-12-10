-- Q2. Where do deliveries take longest, and how often do they arrive late?
-- One row per customer state: delivered orders, average days from purchase to delivery, and
-- the share delivered after the promised date. Each order counts once, although the fact
-- table has one row per item. States with fewer than min_orders delivered orders in the
-- selection are left out, so a handful of orders cannot dominate the chart.
-- Bound parameters: first_day, end_day, all_states, states, all_categories, categories,
-- min_orders.
WITH delivered_orders AS (
    SELECT
        f.order_id,
        c.state AS customer_state,
        min(f.purchased_at) AS purchased_at,
        min(f.delivered_at) AS delivered_at,
        min(f.estimated_delivery_date) AS estimated_delivery_date
    FROM analytics.fct_order_items AS f
    INNER JOIN analytics.dim_customers AS c ON f.customer_id = c.customer_id
    INNER JOIN analytics.dim_products AS p ON f.product_id = p.product_id
    WHERE
        f.order_status = 'delivered'
        AND f.delivered_at IS NOT NULL
        AND f.purchase_date >= :first_day
        AND f.purchase_date < :end_day
        AND (:all_states OR c.state = any(:states))
        AND (:all_categories OR p.category = any(:categories))
    GROUP BY f.order_id, c.state
)

SELECT
    customer_state,
    count(*) AS delivered_orders,
    round(avg(extract(EPOCH FROM delivered_at - purchased_at) / 86400), 1) AS avg_days_to_deliver,
    round(100 * avg(CASE WHEN delivered_at::date > estimated_delivery_date THEN 1 ELSE 0 END), 1) AS pct_late
FROM delivered_orders
GROUP BY customer_state
HAVING count(*) >= :min_orders
ORDER BY avg_days_to_deliver DESC, customer_state ASC;
