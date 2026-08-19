"""Shared Postgres connection helper for the learning_lab scripts.

Reuses the same postgres_ghost_connection env var and psycopg3 pattern as
schema_table_creation/*.py — nothing new to configure.
"""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
DATABASE_URL = os.getenv("postgres_ghost_connection")


def get_connection():
    if not DATABASE_URL:
        raise RuntimeError(
            "postgres_ghost_connection is not set in .env — copy .env.example to "
            ".env and fill it in before running any learning_lab script."
        )
    return psycopg.connect(DATABASE_URL)
