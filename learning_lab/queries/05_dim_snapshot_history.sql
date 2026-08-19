-- Databricks SQL editor. THIS is the query that makes SCD2 click.
--
-- Before Exercise 1: one row.
-- After ex1_step1 + a pipeline re-run: two rows.
-- After ex1_step2 + another re-run: three rows.
--
-- Read dbt_valid_from / dbt_valid_to as "this version of the customer was
-- true during this window." Exactly one row per customer_id should have
-- dbt_valid_to = 9999-12-31 (the "current" row) at any given time — check
-- that too.

SELECT
    customer_id,
    city,
    dbt_valid_from,
    dbt_valid_to,
    dbt_scd_id
FROM walmart.gold.dim_customers
WHERE customer_id = 522
ORDER BY dbt_valid_from;

-- Sanity check: exactly one "current" row per customer_id (dbt_valid_to =
-- 9999-12-31). If this ever returns a customer with 0 or 2+ current rows,
-- something is wrong with the snapshot.
SELECT customer_id, COUNT(*) AS current_row_count
FROM walmart.gold.dim_customers
WHERE dbt_valid_to = DATE'9999-12-31'
GROUP BY customer_id
HAVING COUNT(*) <> 1;

-- Exercise 3: same idea for products — you should see a second version of
-- product 3 with is_active = 'N' after that exercise, sitting right there
-- in the SAME snapshot table as every "real" attribute change. Nothing
-- distinguishes a soft-delete from any other update — that's the gap.
SELECT product_id, product_name, is_active, dbt_valid_from, dbt_valid_to
FROM walmart.gold.dim_products
WHERE product_id = 3
ORDER BY dbt_valid_from;
