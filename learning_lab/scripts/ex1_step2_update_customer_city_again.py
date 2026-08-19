"""
Exercise 1, step 2 — SCD2 walkthrough, part 2 (a THIRD version).

Only run this after you've already run ex1_step1, re-run the pipeline, and
looked at the two-version history in dim_customers. This adds a second
change, moving customer 522 from Chennai to Bangalore.

updated_timestamp is NOT set here — raw.customers has a BEFORE UPDATE
trigger (raw.set_updated_timestamp) that always overwrites it with
clock_timestamp(), so it's set to whatever real moment you run this script.
Wait at least a few seconds after ex1_step1 so the two changes land at
distinct timestamps (that's all the trigger requires — no need to wait
longer than that). See ex1_step1's docstring for why this replaced the old
fixed-date approach, and why the original "orders straddle the change"
alignment described below only holds if your real run times happen to fall
inside the 2026-06-12 → 2026-12-02 order date range for customer 522.

After this change + another pipeline re-run, dim_customers should show
THREE rows for customer 522:
  1. Lake Christina   valid (original) → (whenever ex1_step1 ran)
  2. Chennai          valid (ex1_step1 run time) → (ex1_step2 run time)
  3. Bangalore        valid (ex1_step2 run time) → 9999-12-31 (current)

Check `../queries/06_fact_point_in_time.sql` to see which of the 5 orders
for customer 522 ends up pointing at which version, based on where your
actual run timestamps landed relative to each order_timestamp.
"""

from _db import get_connection

CUSTOMER_ID = 522
NEW_CITY = "Bangalore"


def main():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT city, updated_timestamp FROM raw.customers WHERE customer_id = %s",
            (CUSTOMER_ID,),
        )
        before = cur.fetchone()
        if before is None:
            raise SystemExit(f"customer_id={CUSTOMER_ID} not found in raw.customers")
        if before[0] != "Chennai":
            print(
                f"Warning: expected current city to be 'Chennai' (from ex1_step1), "
                f"found {before[0]!r} instead. Continuing anyway."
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
    print("\nDone. Re-run the pipeline again, then run the Exercise 1 queries once more.")


if __name__ == "__main__":
    main()
