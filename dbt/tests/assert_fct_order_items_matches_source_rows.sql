-- The fact must have exactly one row per source order item, and at least one row.
-- A difference means a join dropped rows or fanned out (double counting).
WITH counts AS (
    SELECT
        (SELECT COUNT(*) FROM {{ ref('fct_order_items') }}) AS fact_rows,
        (SELECT COUNT(*) FROM {{ source('olist', 'order_items') }}) AS source_rows
)

SELECT *
FROM counts
WHERE fact_rows = 0 OR fact_rows <> source_rows
