"""Duration-curve pricing for AGR Rentals.

The weekly rate falls as the committed hire length rises. Breakpoints mirror the
financial model's Inputs tab — keep them in sync (or load from shared config
later). Money is Decimal, never float.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from math import ceil

CENTS = Decimal("0.01")

DURATION_CURVE: list[tuple[int, Decimal]] = [
    (1, Decimal("99")),
    (4, Decimal("47")),
    (12, Decimal("32")),
]
DELIVERY_FEE = Decimal("25")
MIN_WEEKS = 1


def _money(x: Decimal) -> Decimal:
    return x.quantize(CENTS, rounding=ROUND_HALF_UP)


def weeks_between(start: datetime, end: datetime) -> int:
    """Whole weeks, rounded up, minimum 1 (hire is billed per week)."""
    days = (end - start).total_seconds() / 86400
    return max(MIN_WEEKS, ceil(days / 7))


def weekly_rate(weeks: int, curve=DURATION_CURVE) -> Decimal:
    """Per-week rate for a committed duration: linear interpolation between
    breakpoints, clamped at the ends."""
    if weeks <= curve[0][0]:
        return _money(curve[0][1])
    if weeks >= curve[-1][0]:
        return _money(curve[-1][1])
    for (w0, r0), (w1, r1) in zip(curve, curve[1:]):
        if w0 <= weeks <= w1:
            t = Decimal(weeks - w0) / Decimal(w1 - w0)
            return _money(r0 + t * (r1 - r0))
    return _money(curve[-1][1])  # unreachable


@dataclass
class Quote:
    weeks: int
    weekly_rate: Decimal
    hire_total: Decimal
    delivery_fee: Decimal
    total: Decimal


def quote_for(start: datetime, end: datetime, delivery_fee: Decimal = DELIVERY_FEE) -> Quote:
    weeks = weeks_between(start, end)
    rate = weekly_rate(weeks)
    hire_total = _money(rate * weeks)
    return Quote(weeks, rate, hire_total, delivery_fee, _money(hire_total + delivery_fee))
