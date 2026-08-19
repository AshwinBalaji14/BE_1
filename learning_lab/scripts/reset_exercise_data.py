"""
Restore raw.customers / raw.products to their original CSV values, and
delete the order/order_items inserted by Exercise 2 — so you can redo the
exercises from a clean starting point.

This resets the RAW layer only. It deliberately does NOT touch dim_customers
/ dim_products (the gold snapshots) — those keep every version you generated
as history, which is the whole point of the exercise. If you want a fully
clean slate including snapshot history, see the "Full reset" note at the
bottom of ../README.md (it involves dropping and rebuilding the gold schema,
which is a bigger, deliberate action — not something this script does for
you).

updated_timestamp is NOT set here — raw.customers/raw.products have a
BEFORE UPDATE trigger (raw.set_updated_timestamp) that always overwrites it
with clock_timestamp(), so this reset gets its own fresh timestamp rather
than restoring the original CSV-seeded value.
"""

from _db import get_connection

# Original values, straight from walmart_dataset/data/customers.csv and
# products.csv — see learning_lab/README.md for how these were found.
ORIGINAL_CUSTOMER_522_CITY = "Lake Christina"
ORIGINAL_PRODUCT_3_IS_ACTIVE = "Y"

EX2_ORDER_ID = 10001
EX2_ORDER_ITEM_IDS = (30022, 30023)


def main():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE raw.customers SET city = %s WHERE customer_id = 522",
            (ORIGINAL_CUSTOMER_522_CITY,),
        )
        print(f"raw.customers: customer 522 restored to city={ORIGINAL_CUSTOMER_522_CITY!r}")

        cur.execute(
            "UPDATE raw.products SET is_active = %s WHERE product_id = 3",
            (ORIGINAL_PRODUCT_3_IS_ACTIVE,),
        )
        print(f"raw.products: product 3 restored to is_active={ORIGINAL_PRODUCT_3_IS_ACTIVE!r}")

        cur.execute(
            "DELETE FROM raw.order_items WHERE order_item_id = ANY(%s)",
            (list(EX2_ORDER_ITEM_IDS),),
        )
        cur.execute("DELETE FROM raw.orders WHERE order_id = %s", (EX2_ORDER_ID,))
        print(f"raw.orders / raw.order_items: order {EX2_ORDER_ID} and its lines deleted")

    conn.commit()
    conn.close()
    print(
        "\nRaw layer reset. Re-run the pipeline to propagate this reset downstream — "
        "note dim_customers/dim_products will still show the extra historical "
        "versions from your exercise runs, which is expected."
    )


if __name__ == "__main__":
    main()
