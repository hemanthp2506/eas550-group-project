-- Query investigated with EXPLAIN (ANALYZE, BUFFERS): monthly sales for one seller, the kind
-- of lookup a seller page in the application will run. The seller is the one with the most
-- units in our subset, so the result is the same on every rebuild of the same data.
SELECT
    d.year_month,
    count(*) AS units_sold,
    count(DISTINCT f.order_id) AS orders,
    sum(f.item_price) AS item_revenue,
    sum(f.freight_value) AS freight
FROM analytics.fct_order_items AS f
INNER JOIN analytics.dim_dates AS d ON f.purchase_date = d.date_day
WHERE f.seller_id = '4a3ca9315b744ce9f8e9374361493884'
GROUP BY d.year_month
ORDER BY d.year_month;
