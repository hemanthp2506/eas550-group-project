-- Date dimension. Grain: one row per calendar day, from the first to the last purchase date.
WITH bounds AS (
    SELECT
        MIN(purchase_date) AS first_day,
        MAX(purchase_date) AS last_day
    FROM {{ ref('stg_orders') }}
),

days AS (
    SELECT GENERATE_SERIES(first_day, last_day, INTERVAL '1 day')::date AS date_day
    FROM bounds
)

SELECT
    date_day,
    EXTRACT(YEAR FROM date_day)::integer AS year,
    EXTRACT(QUARTER FROM date_day)::integer AS quarter,
    EXTRACT(MONTH FROM date_day)::integer AS month,
    TO_CHAR(date_day, 'YYYY-MM') AS year_month,
    TO_CHAR(date_day, 'FMMonth') AS month_name,
    EXTRACT(ISODOW FROM date_day)::integer AS day_of_week,
    EXTRACT(ISODOW FROM date_day) IN (6, 7) AS is_weekend
FROM days
