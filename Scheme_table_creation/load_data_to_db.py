"""
File 2: Load CSV Data
Loads all CSV files from walmart_dataset/data/ into the 'raw' schema
using PostgreSQL COPY (via psycopg cursor.copy).
"""

import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv

# ── Load connection string from .env ──
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
DATABASE_URL = os.getenv("postgres_ghost_connection")

# ── Paths & table mapping ──
DATA_DIR = Path(__file__).resolve().parent.parent / "walmart_dataset" / "data"

# Order matters: load parent tables before child tables (FK safety)
CSV_TO_TABLE = {
    "customers.csv":    "raw.customers",
    "stores.csv":       "raw.stores",
    "products.csv":     "raw.products",
    "employees.csv":    "raw.employees",
    "orders.csv":       "raw.orders",
    "order_items.csv":  "raw.order_items",
}


def load_csv(conn, csv_path: Path, table_name: str):
    """Load a single CSV file into a table using COPY."""
    copy_sql = f"COPY {table_name} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"

    with conn.cursor() as cur:
        with cur.copy(copy_sql) as copy:
            with open(csv_path, "r", encoding="utf-8") as f:
                while chunk := f.read(8192):
                    copy.write(chunk)


def main():
    print("Connecting to database...")
    conn = psycopg.connect(DATABASE_URL)

    for csv_file, table_name in CSV_TO_TABLE.items():
        csv_path = DATA_DIR / csv_file

        if not csv_path.exists():
            print(f"  ✗ File not found: {csv_path}")
            continue

        print(f"  Loading {csv_file} → {table_name} ...", end=" ")
        try:
            load_csv(conn, csv_path, table_name)
            conn.commit()
            print("✓")
        except Exception as e:
            conn.rollback()
            print(f"✗ Error: {e}")

    conn.close()
    print("\n✓ Data loading complete!")


if __name__ == "__main__":
    main()
