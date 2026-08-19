-- Run these against Postgres (the "raw" schema) — e.g. via psql, DBeaver, or
-- whatever client you used to load the CSVs. This is the OLTP source system.
--
-- Key teaching point: raw.customers only ever shows the CURRENT value.
-- After Exercise 1, this returns "Chennai" or "Bangalore" — never "Lake
-- Christina" again. There is no history here. History only exists once
-- something downstream (dim_customers) is deliberately built to keep it.

SELECT customer_id, city, updated_timestamp
FROM raw.customers
WHERE customer_id = 522;

-- Exercise 2: the new order and its two line items (one clean, one with a
-- deliberately wrong line_amount)
SELECT order_id, customer_id, store_id, order_timestamp, order_status, total_amount
FROM raw.orders
WHERE order_id = 10001;

SELECT order_item_id, order_id, product_id, quantity, unit_price, line_amount
FROM raw.order_items
WHERE order_id = 10001;

-- Exercise 3: the product soft-delete
SELECT product_id, product_name, is_active, updated_timestamp
FROM raw.products
WHERE product_id = 3;
