-- Databricks SQL editor. This is silver_b.obt_b — everything joined into one
-- wide row per order line. Notice how much you can now see about order
-- 10001 in a SINGLE query, with no joins of your own — that's the entire
-- point of the OBT (see PIPELINE_EXPLAINED.md Stage 4).
--
-- There is no eph_customers/eph_products table to query directly — they're
-- dbt "ephemeral" models, which means they only exist as inlined SQL inside
-- whatever references them (the snapshots). If you want to see what one
-- would have produced, either read the model's .sql file directly
-- (DBT_BE_1/models/gold/ephemeral/eph_customers.sql — it's just a column
-- subset of this same obt_b), or run `dbt compile` and look in
-- DBT_BE_1/target/compiled/.../eph_customers.sql.

SELECT
    order_id, order_item_id, order_timestamp, order_status,
    customer_id, customer_city,
    product_id, product_name,
    quantity, unit_price, line_amount, total_amount
FROM walmart.silver_b.obt_b
WHERE order_id = 10001;

-- Exercise 1: confirm obt_b reflects whatever the CURRENT customer city is
-- for every order — this is exactly why obt_b alone can't answer "what was
-- true at the time," and why the gold layer needs the SCD2 snapshot instead.
SELECT order_id, order_timestamp, customer_city
FROM walmart.silver_b.obt_b
WHERE customer_id = 522
ORDER BY order_timestamp;
