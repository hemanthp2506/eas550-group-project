-- Q1. Which product categories bring in the most item revenue, month by month?
-- Item revenue is the item price in BRL, without freight. The top_n categories by revenue in
-- the selection keep their own name; all others are grouped as 'Other categories'.
-- Canceled and unavailable orders are left out.
-- Bound parameters: first_day, end_day, all_states, states, all_categories, categories, top_n.
WITH monthly AS (
    SELECT
        d.year_month,
        p.category,
        count(*) AS units_sold,
        sum(f.item_price) AS item_revenue
    FROM analytics.fct_order_items AS f
    INNER JOIN analytics.dim_dates AS d ON f.purchase_date = d.date_day
    INNER JOIN analytics.dim_customers AS c ON f.customer_id = c.customer_id
    INNER JOIN analytics.dim_products AS p ON f.product_id = p.product_id
    WHERE
        f.order_status NOT IN ('canceled', 'unavailable')
        AND f.purchase_date >= :first_day
        AND f.purchase_date < :end_day
        AND (:all_states OR c.state = any(:states))
        AND (:all_categories OR p.category = any(:categories))
    GROUP BY d.year_month, p.category
),

top_categories AS (
    SELECT category
    FROM monthly
    GROUP BY category
    ORDER BY sum(item_revenue) DESC, category ASC
    LIMIT :top_n
)

SELECT
    monthly.year_month,
    coalesce(top_categories.category, 'Other categories') AS category,
    top_categories.category IS NULL AS is_other,
    sum(monthly.units_sold)::bigint AS units_sold,
    sum(monthly.item_revenue) AS item_revenue
FROM monthly
LEFT JOIN top_categories ON monthly.category = top_categories.category
GROUP BY monthly.year_month, top_categories.category
ORDER BY monthly.year_month ASC, is_other ASC, item_revenue DESC;
