-- Reconciliation: row counts and money totals at each layer, from the load to the star schema.
-- One row per measure and one column per layer:
--   recorded_at_load  what the latest successful load recorded (ingest schema)
--   olist_3nf         the normalized tables now (olist schema)
--   staging           the dbt staging views (analytics schema)
--   star_schema       the fact table and the dimensions (analytics schema)
-- A blank cell means that layer has no such measure. status is 'match' when every filled-in
-- layer agrees; for the last row, when the count is zero.
-- Read-only. Run with: uv run olist-query sql/reconciliation.sql
-- What each row compares, and why some counts change between layers: docs/reconciliation.md
WITH measures (sort_order, measure_key, measure_name) AS (
    VALUES
    (1, 'orders', 'Orders'),
    (2, 'orders_with_items', 'Orders with at least one item'),
    (3, 'units', 'Units sold (order items)'),
    (4, 'order_lines', 'Order lines (one product in one order)'),
    (5, 'seller_shipments', 'Seller shipments (one seller in one order)'),
    (6, 'item_price', 'Item price total (BRL)'),
    (7, 'freight', 'Freight total (BRL)'),
    (8, 'customer_records', 'Customer records (one per order)'),
    (9, 'customers', 'Customers (people)'),
    (10, 'products', 'Products'),
    (11, 'sellers', 'Sellers'),
    (12, 'categories', 'Product categories'),
    (13, 'days', 'Calendar days, first to last purchase'),
    (14, 'unmatched_fact_rows', 'Fact rows without a matching dimension row')
),

latest_run AS (
    SELECT max(r.run_id) AS run_id
    FROM ingest.runs AS r
    WHERE r.status = 'succeeded'
),

recorded AS (
    SELECT
        CASE tl.table_name
            WHEN 'orders' THEN 'orders'
            WHEN 'order_items' THEN 'units'
            WHEN 'order_lines' THEN 'order_lines'
            WHEN 'order_sellers' THEN 'seller_shipments'
            WHEN 'order_customers' THEN 'customer_records'
            WHEN 'customers' THEN 'customers'
            WHEN 'products' THEN 'products'
            WHEN 'sellers' THEN 'sellers'
            WHEN 'product_categories' THEN 'categories'
        END AS measure_key,
        tl.rows_loaded::numeric AS measure_value
    FROM ingest.table_loads AS tl
    INNER JOIN latest_run ON tl.run_id = latest_run.run_id
    UNION ALL
    SELECT
        CASE m.measure_name
            WHEN 'total_item_price' THEN 'item_price'
            WHEN 'total_item_freight' THEN 'freight'
        END,
        m.measure_value
    FROM ingest.run_measures AS m
    INNER JOIN latest_run ON m.run_id = latest_run.run_id
    WHERE m.measure_name IN ('total_item_price', 'total_item_freight')
),

-- Money is stored once per order line in 3NF, so it is summed per unit: items joined to lines.
units_3nf AS (
    SELECT
        l.item_price,
        l.item_freight_value
    FROM olist.order_items AS i
    INNER JOIN olist.order_lines AS l
        ON
            i.order_id = l.order_id
            AND i.product_id = l.product_id
),

olist_3nf AS (
    SELECT
        'orders' AS measure_key,
        count(*)::numeric AS measure_value
    FROM olist.orders
    UNION ALL
    SELECT
        'orders_with_items',
        count(DISTINCT order_id)
    FROM olist.order_items
    UNION ALL
    SELECT
        'units',
        count(*)
    FROM olist.order_items
    UNION ALL
    SELECT
        'order_lines',
        count(*)
    FROM olist.order_lines
    UNION ALL
    SELECT
        'seller_shipments',
        count(*)
    FROM olist.order_sellers
    UNION ALL
    SELECT
        'item_price',
        sum(item_price)
    FROM units_3nf
    UNION ALL
    SELECT
        'freight',
        sum(item_freight_value)
    FROM units_3nf
    UNION ALL
    SELECT
        'customer_records',
        count(*)
    FROM olist.order_customers
    UNION ALL
    SELECT
        'customers',
        count(*)
    FROM olist.customers
    UNION ALL
    SELECT
        'products',
        count(*)
    FROM olist.products
    UNION ALL
    SELECT
        'sellers',
        count(*)
    FROM olist.sellers
    UNION ALL
    SELECT
        'categories',
        count(*)
    FROM olist.product_categories
    UNION ALL
    SELECT
        'days',
        max(order_purchase_timestamp)::date - min(order_purchase_timestamp)::date + 1
    FROM olist.orders
),

units_staging AS (
    SELECT
        l.unit_price,
        l.unit_freight
    FROM analytics.stg_order_items AS i
    INNER JOIN analytics.stg_order_lines AS l
        ON
            i.order_id = l.order_id
            AND i.product_id = l.product_id
),

staging AS (
    SELECT
        'orders' AS measure_key,
        count(*)::numeric AS measure_value
    FROM analytics.stg_orders
    UNION ALL
    SELECT
        'orders_with_items',
        count(DISTINCT order_id)
    FROM analytics.stg_order_items
    UNION ALL
    SELECT
        'units',
        count(*)
    FROM analytics.stg_order_items
    UNION ALL
    SELECT
        'order_lines',
        count(*)
    FROM analytics.stg_order_lines
    UNION ALL
    SELECT
        'seller_shipments',
        count(*)
    FROM analytics.stg_order_sellers
    UNION ALL
    SELECT
        'item_price',
        sum(unit_price)
    FROM units_staging
    UNION ALL
    SELECT
        'freight',
        sum(unit_freight)
    FROM units_staging
    UNION ALL
    SELECT
        'customer_records',
        count(*)
    FROM analytics.stg_customers
    UNION ALL
    SELECT
        'customers',
        count(DISTINCT customer_unique_id)
    FROM analytics.stg_customers
    UNION ALL
    SELECT
        'products',
        count(*)
    FROM analytics.stg_products
    UNION ALL
    SELECT
        'sellers',
        count(*)
    FROM analytics.stg_sellers
    UNION ALL
    SELECT
        'categories',
        count(*)
    FROM analytics.stg_product_categories
    UNION ALL
    SELECT
        'days',
        max(purchase_date) - min(purchase_date) + 1
    FROM analytics.stg_orders
),

-- The star schema has no table of all orders: the fact holds orders that have items.
star_schema AS (
    SELECT
        'orders_with_items' AS measure_key,
        count(DISTINCT order_id)::numeric AS measure_value
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'units',
        count(*)
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'order_lines',
        count(DISTINCT order_id || '-' || product_id)
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'seller_shipments',
        count(DISTINCT order_id || '-' || seller_id)
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'item_price',
        sum(item_price)
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'freight',
        sum(freight_value)
    FROM analytics.fct_order_items
    UNION ALL
    SELECT
        'customer_records',
        count(*)
    FROM analytics.dim_customers
    UNION ALL
    SELECT
        'customers',
        count(DISTINCT customer_unique_id)
    FROM analytics.dim_customers
    UNION ALL
    SELECT
        'products',
        count(*)
    FROM analytics.dim_products
    UNION ALL
    SELECT
        'sellers',
        count(*)
    FROM analytics.dim_sellers
    UNION ALL
    SELECT
        'categories',
        count(DISTINCT category_name)
    FROM analytics.dim_products
    UNION ALL
    SELECT
        'days',
        count(*)
    FROM analytics.dim_dates
    UNION ALL
    SELECT
        'unmatched_fact_rows',
        count(*)
    FROM analytics.fct_order_items AS f
    LEFT JOIN analytics.dim_products AS p ON f.product_id = p.product_id
    LEFT JOIN analytics.dim_sellers AS s ON f.seller_id = s.seller_id
    LEFT JOIN analytics.dim_customers AS c ON f.customer_id = c.customer_id
    LEFT JOIN analytics.dim_dates AS d ON f.purchase_date = d.date_day
    WHERE
        p.product_id IS NULL
        OR s.seller_id IS NULL
        OR c.customer_id IS NULL
        OR d.date_day IS NULL
)

SELECT
    m.measure_name,
    r.measure_value AS recorded_at_load,
    o.measure_value AS olist_3nf,
    s.measure_value AS staging,
    f.measure_value AS star_schema,
    CASE
        WHEN m.measure_key = 'unmatched_fact_rows'
            THEN CASE WHEN f.measure_value = 0 THEN 'match' ELSE 'MISMATCH' END
        WHEN
            greatest(r.measure_value, o.measure_value, s.measure_value, f.measure_value)
            = least(r.measure_value, o.measure_value, s.measure_value, f.measure_value)
            THEN 'match'
        ELSE 'MISMATCH'
    END AS status
FROM measures AS m
LEFT JOIN recorded AS r ON m.measure_key = r.measure_key
LEFT JOIN olist_3nf AS o ON m.measure_key = o.measure_key
LEFT JOIN staging AS s ON m.measure_key = s.measure_key
LEFT JOIN star_schema AS f ON m.measure_key = f.measure_key
ORDER BY m.sort_order;
