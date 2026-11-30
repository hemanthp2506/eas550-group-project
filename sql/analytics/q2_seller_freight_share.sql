-- Q2. Which sellers charge the most freight compared with the price of what they sell?
-- Sellers with at least 30 units sold: units, orders, average unit price and freight (BRL),
-- and freight as a percentage of item revenue, i.e. how much shipping adds to the bill.
SELECT
    s.seller_id,
    s.city,
    s.state,
    count(*) AS units_sold,
    count(DISTINCT f.order_id) AS orders,
    round(avg(f.item_price), 2) AS avg_unit_price,
    round(avg(f.freight_value), 2) AS avg_unit_freight,
    round(100 * sum(f.freight_value) / sum(f.item_price), 1) AS freight_pct_of_price
FROM analytics.fct_order_items AS f
INNER JOIN analytics.dim_sellers AS s ON f.seller_id = s.seller_id
WHERE f.order_status NOT IN ('canceled', 'unavailable')
GROUP BY s.seller_id, s.city, s.state
HAVING count(*) >= 30
ORDER BY freight_pct_of_price DESC
LIMIT 10;
