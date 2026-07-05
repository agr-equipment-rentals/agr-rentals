"""Enquiry & Quote agent — the highest-admin-load agent, tied together.

Answers a customer, checks live availability, quotes off the duration curve, and
books straight into the transactional DB. Money-touching guardrails (deposits,
refunds, damage) stay above this layer per the architecture doc.
"""
from __future__ import annotations
import json

import anthropic

from .tools import TOOLS, dispatch

MODEL = "claude-sonnet-5"  # set to your current model

SYSTEM = """You are the booking assistant for AGR Rentals, an equipment-hire firm in Thornbury, Bristol.
You help customers hire portable air-con, dehumidifiers and heaters.
- Always call check_availability before promising a unit.
- Always call get_quote before stating a price; quote the total including delivery.
- Only call create_booking once the customer has confirmed dates, unit type and price.
- Be concise and friendly. If nothing is available, offer the nearest alternative dates.
"""


def run(user_message: str, customer_id: str, history: list | None = None) -> str:
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    messages = (history or []) + [{"role": "user", "content": user_message}]

    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages,
        )
        if resp.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for block in resp.content:
                if block.type == "tool_use":
                    args = dict(block.input)
                    args.setdefault("customer_id", customer_id)  # inject; never trust the model here
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(dispatch(block.name, args)),
                    })
            messages.append({"role": "user", "content": results})
            continue
        return "".join(b.text for b in resp.content if b.type == "text")
