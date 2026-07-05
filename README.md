# AGR Rentals

AI-augmented equipment rental — Thornbury, Bristol. Starter repo: the plan, the
numbers, the transactional schema, and the first working AI agent.

## What's in here

```
agr-rentals/
├── docs/
│   ├── 01-business-plan.md              Strategy, seasonality, expansion roadmap
│   ├── 02-ai-agent-architecture.md      The 8-agent ops stack (Snowflake/Fabric)
│   ├── 03-transactional-db-design.md    OLTP design guide (read this before db/)
│   └── AGR-Rentals-Financial-Model.xlsx Capital-aware 3-year model
├── db/
│   ├── schema.sql                       Runnable Postgres schema
│   └── seed.sql                         Demo customer + a small fleet
├── agent/
│   ├── db.py                            Connection helper (psycopg 3)
│   ├── pricing.py                       Duration-curve quoting (Decimal money)
│   ├── booking.py                       Availability + concurrency-safe booking
│   ├── tools.py                         Agent tool schemas + dispatcher
│   └── enquiry_agent.py                 The Enquiry & Quote agent loop
├── tests/test_booking.py               Incl. the double-booking guard test
├── demo.py                              Try the booking flow with no LLM
├── requirements.txt · .env.example · .gitignore
```

## The architecture in four lines

1. **Postgres** is the live system of record (this repo's `db/` + `agent/`).
2. Data streams one-way into a **warehouse** (Snowflake/Fabric) — the brain.
3. **Agents** do the admin; the Enquiry & Quote agent is built here first.
4. **You** approve anything touching money, legal, or buying.

## Quickstart

```bash
# 1. Provision Postgres (Supabase/Neon/RDS) and set DATABASE_URL
cp .env.example .env        # fill in DATABASE_URL (and ANTHROPIC_API_KEY later)

# 2. Create the schema + demo data
psql "$DATABASE_URL" -f db/schema.sql
psql "$DATABASE_URL" -f db/seed.sql

# 3. Install deps
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 4. Verify the transactional flow — no API key needed
python demo.py
#   -> lists AC-001..AC-003 free, books them one by one, then reports no_availability

# 5. Run the conversational agent (needs ANTHROPIC_API_KEY)
python -c "from agent.enquiry_agent import run; \
print(run('I need an AC unit for 2 weeks from 4 July', \
'11111111-1111-1111-1111-111111111111'))"
```

## The two things worth understanding

- **Double-booking is prevented in the database**, not in app code — an exclusion
  constraint on `hire_units (unit_id, period)` makes an oversell impossible even
  under a race. `booking.py` just inserts and catches the violation. See
  `docs/03-transactional-db-design.md` §4.
- **Pricing follows the duration curve** (`pricing.py`): the weekly rate falls as
  the committed hire lengthens, interpolated between breakpoints that mirror the
  financial model. Swap in the Demand & Pricing agent later for dynamic pricing.

## Build sequence

MVP (here): schema + Enquiry & Quote agent → take real bookings.
Then: deliveries + photos, the outbox → warehouse feed, then the remaining agents
(Dispatch, Finance, Demand & Pricing) per `docs/02-ai-agent-architecture.md`.

## Notes

- Money is `Decimal` / SQL `numeric`, never float.
- Register with the ICO before holding customer data; keep the consent flags in
  `customers` populated.
- `enquiry_agent.py` auto-books within guardrails; keep deposits/refunds/disputes
  behind human approval.
