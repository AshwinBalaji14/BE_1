{{ config(severity='warn') }}

-- Surfaces fact rows that couldn't be matched to a point-in-time dimension
-- version (see the join logic in models/gold/fact/fact_orders.sql). This is
-- expected to sometimes be non-empty with this synthetic dataset, since
-- source timestamps aren't guaranteed to be causally consistent (e.g. an
-- order can be generated with a timestamp older than the earliest snapshot
-- version for its customer). Kept as a warning, not a hard failure.

SELECT
    order_id,
    order_item_id,
    customer_sk,
    product_sk,
    store_sk,
    employee_sk
FROM {{ ref('fact_orders') }}
WHERE customer_sk IS NULL
   OR product_sk IS NULL
   OR store_sk IS NULL
   OR employee_sk IS NULL
