-- Q1. Which product categories bring in the most item revenue each month?
-- Top 3 categories per month: units sold, orders, item revenue (BRL) and the category's
-- share of that month's revenue. Canceled and unavailable orders are left out.
WITH monthly AS (
    SELECT
        d.year_month,
        p.category,
        count(*) AS units_sold,
        count(DISTINCT f.order_id) AS orders,
        sum(f.item_price) AS item_revenue
    FROM analytics.fct_order_items AS f
    INNER JOIN analytics.dim_products AS p ON f.product_id = p.product_id
    INNER JOIN analytics.dim_dates AS d ON f.purchase_date = d.date_day
    WHERE f.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY d.year_month, p.category
),

ranked AS (
    SELECT
        year_month,
        category,
        units_sold,
        orders,
        item_revenue,
        round(100 * item_revenue / sum(item_revenue) OVER (PARTITION BY year_month), 1) AS pct_of_month,
        rank() OVER (PARTITION BY year_month ORDER BY item_revenue DESC) AS rank_in_month
    FROM monthly
)

SELECT
    year_month,
    rank_in_month,
    category,
    units_sold,
    orders,
    item_revenue,
    pct_of_month
FROM ranked
WHERE rank_in_month <= 3
ORDER BY year_month, rank_in_month;
