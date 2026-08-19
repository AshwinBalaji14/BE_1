"""
Exercise 1, step 1 — SCD2 walkthrough, part 1.

Customer 522 ("Katelyn Rocha") has 5 existing orders spread from 2026-06-12
to 2026-12-02 — that's why this customer was picked: some orders happened
before this change, some after, which is exactly what makes the SCD2 demo
visible.

This script moves them from Lake Christina to Chennai. updated_timestamp is
NOT set here — raw.customers now has a BEFORE UPDATE trigger
(raw.set_updated_timestamp, see schema_table_creation/create_schema_tables.py)
that always overwrites it with clock_timestamp() (the real time you ran this
script), so any value passed in from Python would be silently discarded
anyway. This is deliberate: it's what closed the bug where a manually-set
updated_timestamp could end up behind the connector's watermark and get
skipped by the incremental CDC/silver_t layers (see the customer 522
"coimbatore" incident).

Caveat this creates for the walkthrough below: the original version of this
exercise picked a fixed "as of" date (2026-10-20) chosen to fall between two
of customer 522's order timestamps, so the demo cleanly showed some orders
before the change and some after. With updated_timestamp now pinned to real
wall-clock time, the actual split point is whatever moment you run this
script — it will NOT line up with 2026-10-20 unless that happens to be today.
Check `../queries/06_fact_point_in_time.sql` after re-running the pipeline to
see where your actual split landed relative to the 5 order timestamps.

What to expect after this change + a pipeline re-run (see ../README.md
Exercise 1):
  - raw.customers shows ONLY "Chennai" now — Postgres is OLTP, it overwrites,
    it does not keep history.
  - dim_customers (the SCD2 snapshot) gains a SECOND row for customer 522:
    the old "Lake Christina" version gets dbt_valid_to = (the real time you
    ran this), and a new "Chennai" version starts from that same moment.
  - fact_orders: any order with order_timestamp before that moment still
    points at the OLD dimension version; any order after it points at the
    NEW version.

Run this once, re-run the pipeline, run the Exercise 1 queries — THEN run
ex1_step2 for a third version (wait at least a few seconds between the two
scripts so the two updates get distinct timestamps).
"""

from _db import get_connection

CUSTOMER_ID = 522
NEW_CITY = "Chennai"


def main():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT city, updated_timestamp FROM raw.customers WHERE customer_id = %s",
            (CUSTOMER_ID,),
        )
        before = cur.fetchone()
        if before is None:
            raise SystemExit(
                f"customer_id={CUSTOMER_ID} not found in raw.customers — "
                "has the raw schema been seeded? (schema_table_creation/*.py)"
            )
        print(f"Before: city={before[0]!r}, updated_timestamp={before[1]}")

        cur.execute(
            """
            UPDATE raw.customers
            SET city = %s
            WHERE customer_id = %s
            RETURNING updated_timestamp
            """,
            (NEW_CITY, CUSTOMER_ID),
        )
        (new_timestamp,) = cur.fetchone()
    conn.commit()
    conn.close()

    print(f"After:  city={NEW_CITY!r}, updated_timestamp={new_timestamp} (set by trigger)")
    print(
        "\nDone. Now trigger the CDC ingest + dbt re-run (see learning_lab/README.md "
        "Exercise 1, step 1b) before running ex1_step2."
    )


if __name__ == "__main__":
    main()
