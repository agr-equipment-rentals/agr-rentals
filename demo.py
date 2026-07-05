"""Verify the transactional booking flow without the LLM.
Prereqs: db/schema.sql + db/seed.sql loaded, DATABASE_URL set."""
from datetime import datetime, timezone

from agent.booking import create_booking, find_available_units
from agent.db import connect

CUSTOMER = "11111111-1111-1111-1111-111111111111"
start = datetime(2026, 7, 4, 9, tzinfo=timezone.utc)
end = datetime(2026, 7, 18, 17, tzinfo=timezone.utc)

with connect() as conn:
    free = find_available_units(conn, "portable_ac", start, end)
    print("Available AC units:", [u["asset_tag"] for u in free])

# Book the same window repeatedly — availability shrinks, then runs out.
for i in range(4):
    r = create_booking(CUSTOMER, "portable_ac", start, end)
    print(f"Booking {i+1}:", r)
