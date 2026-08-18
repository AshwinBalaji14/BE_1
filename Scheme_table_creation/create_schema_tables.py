"""
File 1: Create Schema & Tables
Creates the 'raw' schema and all Walmart tables inside it.
"""

import psycopg
from dotenv import load_dotenv
import os

# ── Load connection string from .env ──
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
DATABASE_URL = os.getenv("postgres_ghost_connection")

# ── DDL: Schema + Tables ──
DDL_SQL = """
-- Create schema
CREATE SCHEMA IF NOT EXISTS raw;

-- Customers
CREATE TABLE IF NOT EXISTS raw.customers (
    customer_id    BIGINT PRIMARY KEY,
    first_name     VARCHAR(100),
    last_name      VARCHAR(100),
    email          VARCHAR(255),
    phone          VARCHAR(50),
    city           VARCHAR(100),
    province       VARCHAR(100),
    country        VARCHAR(100),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);

-- Stores
CREATE TABLE IF NOT EXISTS raw.stores (
    store_id       BIGINT PRIMARY KEY,
    store_name     VARCHAR(255),
    city           VARCHAR(100),
    province       VARCHAR(100),
    country        VARCHAR(100),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);

-- Products
CREATE TABLE IF NOT EXISTS raw.products (
    product_id     BIGINT PRIMARY KEY,
    product_name   VARCHAR(255),
    category       VARCHAR(100),
brand          VARCHAR(100),
    price          NUMERIC(10,2),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);

-- Employees
CREATE TABLE IF NOT EXISTS raw.employees (
    employee_id    BIGINT PRIMARY KEY,
    store_id       BIGINT,
    first_name     VARCHAR(100),
    last_name      VARCHAR(100),
    email          VARCHAR(255),
    job_title      VARCHAR(100),
    salary         NUMERIC(10,2),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);

-- Orders
CREATE TABLE IF NOT EXISTS raw.orders (
    order_id       BIGINT PRIMARY KEY,
    customer_id    BIGINT,
    store_id       BIGINT,
    order_timestamp    TIMESTAMP,
    payment_method VARCHAR(50),
    order_status   VARCHAR(50),
    total_amount   NUMERIC(12,2),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);

-- Order Items
CREATE TABLE IF NOT EXISTS raw.order_items (
    order_item_id  BIGINT PRIMARY KEY,
    order_id       BIGINT,
    product_id     BIGINT,
    quantity       INT,
    unit_price     NUMERIC(10,2),
    line_amount    NUMERIC(12,2),
    created_timestamp  TIMESTAMP,
    updated_timestamp  TIMESTAMP,
    is_active      CHAR(1)
);
"""


def main():
    print("Connecting to database...")
    conn = psycopg.connect(DATABASE_URL)

    with conn.cursor() as cur:
        cur.execute(DDL_SQL)

    conn.commit()
    conn.close()
    print("✓ Schema 'raw' and all tables created successfully.")


if __name__ == "__main__":
    main()
