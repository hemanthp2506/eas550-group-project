-- One row per order, with clearer column names and plain types.
SELECT
    order_id::text AS order_id,
    customer_id::text AS customer_id,
    order_status,
    order_purchase_timestamp AS purchased_at,
    order_purchase_timestamp::date AS purchase_date,
    order_approved_at AS approved_at,
    order_delivered_carrier_date AS shipped_at,
    order_delivered_customer_date AS delivered_at,
    order_estimated_delivery_date AS estimated_delivery_date
FROM {{ source('olist', 'orders') }}
