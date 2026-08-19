"""
One-time remediation: unstick a raw row whose updated_timestamp is already
behind the bronze connector's watermark (the customer_id=522 "coimbatore"
incident — see PIPELINE_EXPLAINED.md discussion / chat history for the full
diagnosis).

raw.customers now has a BEFORE UPDATE trigger (raw.set_updated_timestamp,
added in schema_table_creation/create_schema_tables.py) that always stamps
updated_timestamp = clock_timestamp() on every update. That trigger is the
permanent fix going forward — it stops anyone from ever again writing a
timestamp the incremental connector will reject.

But it also means a plain UPDATE can no longer push updated_timestamp ahead
of a watermark that's already polluted with a fictional future date
(2026-10-20, seeded by the Exercise 1 walkthrough): clock_timestamp() today
is still earlier than that. So THIS script, and only for this one-time
cleanup, temporarily disables the trigger, sets updated_timestamp explicitly
past the watermark, and re-enables the trigger immediately after — all
inside one transaction. Don't reach for DISABLE TRIGGER as a general pattern;
it exists here only to repair state the trigger wasn't installed in time to
prevent.

Usage:
    python fix_stale_customer_timestamp.py <customer_id> [watermark]

    watermark defaults to 2026-10-20 00:00:00 (the known polluted bronze
    watermark for raw.customers at time of writing). Pass an explicit value
    if you've since re-run ex1_step2 (watermark would be 2026-11-15) or
    checked a newer max in walmart.bronze.customers.
"""

import sys
from datetime import datetime, timedelta

from _db import get_connection

DEFAULT_WATERMARK = "2026-10-20 00:00:00"
TRIGGER_NAME = "trg_set_updated_timestamp"


def main():
    if len(sys.argv) < 2:
        raise SystemExit(f"Usage: python {sys.argv[0]} <customer_id> [watermark]")

    customer_id = int(sys.argv[1])
    watermark = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_WATERMARK
    watermark_dt = datetime.fromisoformat(watermark)
    new_timestamp = watermark_dt + timedelta(seconds=1)

    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT city, updated_timestamp FROM raw.customers WHERE customer_id = %s",
            (customer_id,),
        )
        before = cur.fetchone()
        if before is None:
            raise SystemExit(f"customer_id={customer_id} not found in raw.customers")

        city, current_ts = before
        print(f"Before: city={city!r}, updated_timestamp={current_ts}")

        if current_ts is not None and current_ts > watermark_dt:
            print(
                f"updated_timestamp ({current_ts}) is already after the watermark "
                f"({watermark_dt}) — nothing to fix."
            )
            conn.close()
            return

        cur.execute(f"ALTER TABLE raw.customers DISABLE TRIGGER {TRIGGER_NAME}")
        try:
            cur.execute(
                "UPDATE raw.customers SET updated_timestamp = %s WHERE customer_id = %s",
                (new_timestamp, customer_id),
            )
        finally:
            cur.execute(f"ALTER TABLE raw.customers ENABLE TRIGGER {TRIGGER_NAME}")
    conn.commit()
    conn.close()

    print(f"After:  city={city!r}, updated_timestamp={new_timestamp}")
    print(
        "\nDone. Re-run the pipeline (ingest_cdc) so the connector picks this row up "
        f"— its updated_timestamp is now past the {watermark_dt} watermark. Any *future* "
        "update to this row will go through the trigger normally (real clock time)."
    )


if __name__ == "__main__":
    main()
