-- Databricks SQL editor. This is the query that proves the Priority-1 fix
-- (fact_orders joining dimensions point-in-time) actually works, using data
-- you generated yourself instead of taking it on faith.
--
-- Expected result after both ex1_step1 and ex1_step2 + a full re-run:
--   order 4288 (2026-06-12) -> customer_sk from the "Lake Christina" version
--   order 9430 (2026-06-17) -> "Lake Christina"
--   order 4116 (2026-10-07) -> "Lake Christina"
--   order 1704 (2026-11-02) -> "Chennai"
--   order 1    (2026-12-02) -> "Bangalore"
--   order 10001 (2026-12-10, from Exercise 2) -> "Bangalore"
--
-- Three different cities for the same customer, each one correct for the
-- order it's attached to. This is the entire payoff of Exercise 1.

SELECT
    f.order_id,
    f.order_timestamp,
    f.customer_sk,
    d.city AS city_at_time_of_order,
    d.dbt_valid_from,
    d.dbt_valid_to
FROM walmart.gold.fact_orders f
LEFT JOIN walmart.gold.dim_customers d
    ON f.customer_sk = d.dbt_scd_id
WHERE f.customer_id = 522
ORDER BY f.order_timestamp;

-- Exercise 2: the two line items on order 10001, and whether each
-- reconciles (quantity * unit_price = line_amount)
SELECT
    order_id, order_item_id, quantity, unit_price, line_amount,
    is_line_amount_reconciled, is_return, is_completed, is_cancelled
FROM walmart.gold.fact_orders
WHERE order_id = 10001;

-- How much of the whole fact table currently fails to reconcile? (should be
-- 1 row — order_item_id 30023 — unless real data quality issues exist too)
SELECT COUNT(*) AS unreconciled_rows
FROM walmart.gold.fact_orders
WHERE is_line_amount_reconciled = false;

-- Any fact rows that couldn't be matched to a dimension version at all
-- (customer_sk/product_sk/store_sk/employee_sk null) — same query as
-- DBT_BE_1/tests/test_fact_orders_dimension_match.sql, run manually so you
-- can see the actual rows instead of just a pass/fail
SELECT order_id, order_item_id, customer_sk, product_sk, store_sk, employee_sk
FROM walmart.gold.fact_orders
WHERE customer_sk IS NULL OR product_sk IS NULL OR store_sk IS NULL OR employee_sk IS NULL;
