"""Requires a test Postgres with db/schema.sql + db/seed.sql loaded and
DATABASE_URL set. Run: pytest -q"""
from datetime import datetime, timezone

import pytest
from psycopg import errors

from agent.db import connect
from agent.booking import create_booking

CUSTOMER = "11111111-1111-1111-1111-111111111111"
W1 = datetime(2026, 8, 1, tzinfo=timezone.utc)
W2 = datetime(2026, 8, 15, tzinfo=timezone.utc)


def test_first_booking_succeeds():
    r = create_booking(CUSTOMER, "portable_ac", W1, W2)
    assert r is not None and r.reference.startswith("AGR-")


def test_db_rejects_overlapping_insert():
    """The exclusion constraint must refuse a direct double-book of a taken unit."""
    with connect() as conn:
        unit = conn.execute(
            "select unit_id from hire_units where status <> 'cancelled' limit 1"
        ).fetchone()
        hire = conn.execute(
            "insert into hires (customer_id, status) values (%s,'confirmed') returning id",
            (CUSTOMER,),
        ).fetchone()
        with pytest.raises(errors.ExclusionViolation):
            conn.execute(
                "insert into hire_units (hire_id, unit_id, period, weekly_rate) "
                "values (%s, %s, tstzrange(%s, %s, '[)'), 47)",
                (hire["id"], unit["unit_id"], W1, W2),
            )
        conn.rollback()
