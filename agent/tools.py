"""Agent tool definitions for the Enquiry & Quote agent.

Schemas are model-agnostic (Anthropic tool-use / OpenAI function-calling shape).
Register TOOLS with your runtime — the Anthropic API, a framework, or Snowflake
Cortex Agents via MCP — and route tool calls through dispatch().
"""
from __future__ import annotations
from datetime import datetime

from .booking import find_available_units, create_booking
from .pricing import quote_for
from .db import connect

TOOLS = [
    {
        "name": "check_availability",
        "description": "List AGR units of a given type that are free for a date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "unit_type": {"type": "string",
                              "enum": ["portable_ac", "dehumidifier", "heater", "air_purifier"]},
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"},
            },
            "required": ["unit_type", "start", "end"],
        },
    },
    {
        "name": "get_quote",
        "description": "Price a hire for a date range using AGR's duration curve.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"},
            },
            "required": ["start", "end"],
        },
    },
    {
        "name": "create_booking",
        "description": "Reserve the first available unit of a type for a customer. Concurrency-safe.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "unit_type": {"type": "string"},
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"},
            },
            "required": ["customer_id", "unit_type", "start", "end"],
        },
    },
]


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def dispatch(name: str, args: dict) -> dict:
    """Execute a tool call and return a JSON-serialisable result."""
    if name == "check_availability":
        with connect() as conn:
            units = find_available_units(conn, args["unit_type"], _dt(args["start"]), _dt(args["end"]))
        return {"available": [u["asset_tag"] for u in units], "count": len(units)}

    if name == "get_quote":
        q = quote_for(_dt(args["start"]), _dt(args["end"]))
        return {"weeks": q.weeks, "weekly_rate": float(q.weekly_rate),
                "hire_total": float(q.hire_total), "delivery_fee": float(q.delivery_fee),
                "total": float(q.total)}

    if name == "create_booking":
        r = create_booking(args["customer_id"], args["unit_type"], _dt(args["start"]), _dt(args["end"]))
        if r is None:
            return {"booked": False, "reason": "no_availability"}
        return {"booked": True, "reference": r.reference, "unit": r.unit_asset_tag, "total": r.total}

    raise ValueError(f"unknown tool: {name}")
