-- Databricks SQL editor. This is silver_t — deduplicated, "one row per
-- entity, reflecting the latest known state." Compare this to bronze: if
-- CDC ever redelivered a row, bronze could have duplicates; silver_t should
-- always have exactly one row per customer_id.
--
-- Key teaching point: silver_t looks almost identical to raw/bronze right
-- now (see PIPELINE_EXPLAINED.md — it's a trust/efficiency layer, not a
-- reshaping layer). Notice it does NOT keep history either — just like raw,
-- it only shows the current value. History doesn't appear until the gold
-- snapshot layer.

SELECT customer_id, city, updated_timestamp, processed_at
FROM walmart.silver_t.customers_t
WHERE customer_id = 522;

-- Sanity check: exactly one row per customer_id (proves dedup is working —
-- or exposes it if it isn't)
SELECT customer_id, COUNT(*) AS row_count
FROM walmart.silver_t.customers_t
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- Exercise 2: confirm the incremental run picked up exactly the new rows
SELECT order_id, customer_id, store_id, order_timestamp, order_status, total_amount, processed_at
FROM walmart.silver_t.orders_t
WHERE order_id = 10001;

SELECT order_item_id, order_id, product_id, quantity, unit_price, line_amount, processed_at
FROM walmart.silver_t.order_items_t
WHERE order_id = 10001;

-- Exercise 3
SELECT product_id, product_name, is_active, updated_timestamp
FROM walmart.silver_t.products_t
WHERE product_id = 3;
