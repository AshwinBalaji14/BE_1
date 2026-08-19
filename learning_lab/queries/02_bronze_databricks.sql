-- Run these in the Databricks SQL editor (or `dbt show --inline "..."` from
-- the DBT_BE_1 folder). Adjust `walmart.` if your DATABRICKS_CATALOG isn't
-- named "walmart".
--
-- Key teaching point: this is what your CDC job actually captured. If a row
-- doesn't show up here after you trigger ingest_cdc, the problem is in the
-- CDC job itself, not in dbt — this query is how you tell the difference.

SELECT customer_id, city, updated_timestamp
FROM walmart.bronze.customers
WHERE customer_id = 522;

-- Exercise 2
SELECT order_id, customer_id, store_id, order_timestamp, order_status, total_amount
FROM walmart.bronze.orders
WHERE order_id = 10001;

SELECT order_item_id, order_id, product_id, quantity, unit_price, line_amount
FROM walmart.bronze.order_items
WHERE order_id = 10001;

-- Exercise 3
SELECT product_id, product_name, is_active, updated_timestamp
FROM walmart.bronze.products
WHERE product_id = 3;
