"""
Exercise 2 — trace a brand-new order end-to-end, and trip a data-quality flag
on purpose.

Inserts order_id=10001 for customer 522 (same customer as Exercise 1 —
if you've already run that exercise, this order lands after both city
changes, so it should point at the "Bangalore" dimension version) with TWO
line items:

  - order_item_id=30022 (product 1, "After Product"): quantity * unit_price
    correctly equals line_amount. This is the "normal" row.
  - order_item_id=30023 (product 2, "Participant Product"): line_amount is
    DELIBERATELY wrong (quantity * unit_price = 421.83, but line_amount is
    set to 999.99). This is the row that should trip
    fact_orders.is_line_amount_reconciled = false, and the warn-severity
    test_fact_orders_dimension_match-style check pattern.

order_status is set to 'Returned', so you can also check is_return in
fact_orders for this order.

What to trace after this + a pipeline re-run (see ../README.md Exercise 2):
  raw.orders / raw.order_items (the new rows exist)
  -> bronze.orders / bronze.order_items (CDC picked them up)
  -> silver_t.orders_t / order_items_t (incremental run added exactly these rows)
  -> silver_b.obt_b (the join assembled a full row for each line item)
  -> gold.fact_orders (two rows, order_id=10001: one reconciled, one not)
"""

from _db import get_connection

ORDER_ID = 10001
CUSTOMER_ID = 522
STORE_ID = 10
ORDER_TIMESTAMP = "2026-12-10 10:00:00"
PAYMENT_METHOD = "Online"
ORDER_STATUS = "Returned"

# order-level total_amount reflects what actually got recorded (sum of the
# two line_amounts below, INCLUDING the intentionally-wrong one) — this is
# realistic: the order header total reconciles with sum(line_amount), even
# though line 30023 itself doesn't reconcile against quantity * unit_price.
TOTAL_AMOUNT = 328.62 + 999.99  # = 1328.61

LINE_ITEMS = [
    # (order_item_id, product_id, quantity, unit_price, line_amount)
    (30022, 1, 2, 164.31, 328.62),   # correct: 2 * 164.31 = 328.62
    (30023, 2, 3, 140.61, 999.99),   # WRONG on purpose: 3 * 140.61 = 421.83, not 999.99
]


def main():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM raw.orders WHERE order_id = %s", (ORDER_ID,))
        if cur.fetchone():
            raise SystemExit(
                f"order_id={ORDER_ID} already exists — run "
                "reset_exercise_data.py first if you want to redo this exercise."
            )

        cur.execute(
            """
            INSERT INTO raw.orders
                (order_id, customer_id, store_id, order_timestamp, payment_method,
                 order_status, total_amount, created_timestamp, updated_timestamp, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Y')
            """,
            (
                ORDER_ID, CUSTOMER_ID, STORE_ID, ORDER_TIMESTAMP, PAYMENT_METHOD,
                ORDER_STATUS, TOTAL_AMOUNT, ORDER_TIMESTAMP, ORDER_TIMESTAMP,
            ),
        )

        for order_item_id, product_id, quantity, unit_price, line_amount in LINE_ITEMS:
            cur.execute(
                """
                INSERT INTO raw.order_items
                    (order_item_id, order_id, product_id, quantity, unit_price,
                     line_amount, created_timestamp, updated_timestamp, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Y')
                """,
                (
                    order_item_id, ORDER_ID, product_id, quantity, unit_price,
                    line_amount, ORDER_TIMESTAMP, ORDER_TIMESTAMP,
                ),
            )

    conn.commit()
    conn.close()

    print(f"Inserted order_id={ORDER_ID} (customer {CUSTOMER_ID}, status={ORDER_STATUS})")
    for order_item_id, product_id, quantity, unit_price, line_amount in LINE_ITEMS:
        expected = round(quantity * unit_price, 2)
        flag = "OK" if expected == line_amount else f"MISMATCH (expected {expected})"
        print(f"  line {order_item_id}: product {product_id}, "
              f"{quantity} x {unit_price} -> line_amount={line_amount}  [{flag}]")
    print("\nDone. Now re-run the pipeline and run the Exercise 2 queries.")


if __name__ == "__main__":
    main()
