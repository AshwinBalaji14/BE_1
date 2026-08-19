-- Grain: one row per order line item (order_item_id).
-- total_amount is an ORDER-level measure and repeats across every line item
-- belonging to the same order — do not SUM(total_amount) across fact rows to
-- get order totals (it double counts). Use SUM(line_amount) for line-level
-- revenue, or dedupe on order_id first if you need order-header totals.

with fact_source as (

    select
        order_id,
        order_item_id,
        order_timestamp,
        payment_method,
        order_status,
        customer_id,
        store_id,
        employee_id,
        product_id,
        total_amount,
        quantity,
        unit_price,
        line_amount
    from {{ ref('obt_b') }}

)

select
    -- degenerate dimensions: describe the transaction itself, not a reusable
    -- entity, so they stay on the fact rather than getting their own dimension
    fs.order_id,
    fs.order_item_id,
    fs.order_timestamp,
    fs.payment_method,
    fs.order_status,

    -- surrogate keys: the version of each dimension that was active at the
    -- moment this order happened (point-in-time correct), not whatever that
    -- customer/product/store/employee looks like today
    dc.dbt_scd_id as customer_sk,
    dp.dbt_scd_id as product_sk,
    ds.dbt_scd_id as store_sk,
    de.dbt_scd_id as employee_sk,

    -- business keys, kept alongside the surrogate keys for debugging/joins
    fs.customer_id,
    fs.product_id,
    fs.store_id,
    fs.employee_id,

    -- measures
    fs.quantity,
    fs.unit_price,
    fs.line_amount,
    fs.total_amount,

    -- data-quality flag: does quantity * unit_price reconcile with line_amount?
    (fs.line_amount = round(fs.quantity * fs.unit_price, 2)) as is_line_amount_reconciled,

    -- business flags derived from order_status, so BI tools don't each
    -- re-implement this logic with their own string comparisons
    (fs.order_status = 'Returned')  as is_return,
    (fs.order_status = 'Cancelled') as is_cancelled,
    (fs.order_status = 'Completed') as is_completed

from fact_source fs

left join {{ ref('dim_customers') }} dc
    on fs.customer_id = dc.customer_id
    and fs.order_timestamp >= dc.dbt_valid_from
    and fs.order_timestamp <  dc.dbt_valid_to

left join {{ ref('dim_products') }} dp
    on fs.product_id = dp.product_id
    and fs.order_timestamp >= dp.dbt_valid_from
    and fs.order_timestamp <  dp.dbt_valid_to

left join {{ ref('dim_stores') }} ds
    on fs.store_id = ds.store_id
    and fs.order_timestamp >= ds.dbt_valid_from
    and fs.order_timestamp <  ds.dbt_valid_to

left join {{ ref('dim_employees') }} de
    on fs.employee_id = de.employee_id
    and fs.order_timestamp >= de.dbt_valid_from
    and fs.order_timestamp <  de.dbt_valid_to
