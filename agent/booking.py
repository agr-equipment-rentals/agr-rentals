"""Availability + concurrency-safe booking against the AGR transactional schema.

The double-booking guard lives in the database (an exclusion constraint), so the
logic here stays simple: try to insert; if the DB rejects an overlap
(SQLSTATE 23P01), move to the next free unit. No app-level locking required.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime

from psycopg import errors
from psycopg.types.json import Json

from .db import connect
from .pricing import quote_for, weekly_rate, weeks_between


@dataclass
class BookingResult:
    reference: str
    unit_asset_tag: str
    total: float


def find_available_units(conn, unit_type: str, start: datetime, end: datetime) -> list[dict]:
    """Units of `unit_type` with no live booking overlapping [start, end)."""
    sql = """
        select u.id, u.asset_tag
        from units u
        where u.unit_type = %(unit_type)s
          and u.status <> 'retired'
          and not exists (
            select 1 from hire_units hu
            where hu.unit_id = u.id
              and hu.status <> 'cancelled'
              and hu.period && tstzrange(%(start)s, %(end)s, '[)')
          )
        order by u.asset_tag
    """
    with conn.cursor() as cur:
        cur.execute(sql, {"unit_type": unit_type, "start": start, "end": end})
        return cur.fetchall()


def create_booking(customer_id: str, unit_type: str,
                   start: datetime, end: datetime) -> BookingResult | None:
    """Reserve the first free unit of `unit_type` for [start, end).

    Returns None if nothing is available. Safe under concurrency: the exclusion
    constraint guarantees no oversell even if two requests race.
    """
    q = quote_for(start, end)
    rate = weekly_rate(weeks_between(start, end))

    with connect() as conn:
        for unit in find_available_units(conn, unit_type, start, end):
            try:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "insert into hires (customer_id, status, quoted_total) "
                            "values (%s, 'confirmed', %s) returning id, reference",
                            (customer_id, q.total),
                        )
                        hire = cur.fetchone()
                        cur.execute(
                            "insert into hire_units "
                            "(hire_id, unit_id, period, weekly_rate, line_total, status) "
                            "values (%s, %s, tstzrange(%s, %s, '[)'), %s, %s, 'reserved')",
                            (hire["id"], unit["id"], start, end, rate, q.hire_total),
                        )
                        cur.execute(
                            "insert into outbox_events "
                            "(entity_type, entity_id, event_type, payload) "
                            "values ('hire', %s, 'hire.confirmed', %s)",
                            (hire["id"], Json({
                                "reference": hire["reference"],
                                "unit_id": str(unit["id"]),
                                "total": float(q.total),
                            })),
                        )
                return BookingResult(hire["reference"], unit["asset_tag"], float(q.total))
            except errors.ExclusionViolation:
                # Another booking grabbed this unit first — transaction already
                # rolled back; try the next available unit.
                continue
    return None
