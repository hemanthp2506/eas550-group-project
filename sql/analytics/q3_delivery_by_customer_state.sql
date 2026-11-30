-- Q3. How long do deliveries take in each customer state, and how often are they late?
-- Order dates repeat on every item row of the fact table, so the CTE first collapses it to
-- one row per delivered order. Averaging over items instead would count a 3-item order
-- three times.
WITH delivered_orders AS (
    SELECT
        order_id,
        customer_id,
        min(purchased_at) AS purchased_at,
        min(delivered_at) AS delivered_at,
        min(estimated_delivery_date) AS estimated_delivery_date,
        sum(item_total) AS order_value
    FROM analytics.fct_order_items
    WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
    GROUP BY order_id, customer_id
)

SELECT
    c.state AS customer_state,
    count(*) AS delivered_orders,
    round(avg(extract(EPOCH FROM o.delivered_at - o.purchased_at) / 86400), 1) AS avg_days_to_deliver,
    round(100 * avg(CASE WHEN o.delivered_at::date > o.estimated_delivery_date THEN 1 ELSE 0 END), 1) AS pct_late,
    round(avg(o.order_value), 2) AS avg_order_value
FROM delivered_orders AS o
INNER JOIN analytics.dim_customers AS c ON o.customer_id = c.customer_id
GROUP BY c.state
HAVING count(*) >= 50
ORDER BY pct_late DESC;
