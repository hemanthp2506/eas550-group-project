-- The values the dashboard's filters may take, read from the star schema.
-- The dashboard accepts a filter value only if it appears in this list.
SELECT
    'month' AS filter_name,
    year_month AS filter_value
FROM analytics.dim_dates
UNION
SELECT
    'state' AS filter_name,
    state AS filter_value
FROM analytics.dim_customers
UNION
SELECT
    'category' AS filter_name,
    category AS filter_value
FROM analytics.dim_products
ORDER BY filter_name, filter_value;
