"""Postgres connection helper (psycopg 3)."""
from __future__ import annotations
import os
import psycopg
from psycopg.rows import dict_row


def connect() -> psycopg.Connection:
    """Open a connection using $DATABASE_URL. Rows come back as dicts."""
    dsn = os.environ["DATABASE_URL"]
    return psycopg.connect(dsn, row_factory=dict_row)
