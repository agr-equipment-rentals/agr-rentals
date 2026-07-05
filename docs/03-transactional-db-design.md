# AGR Rentals — Transactional (OLTP) Database Design

*You know the analytical side cold. This is what's different when the database is the live system of record — plus a runnable schema (`AGR-schema.sql`).*

---

## 1. The mindset shift: OLAP → OLTP

You've spent 12 years on the read side. The transactional database inverts most of those instincts:

| Analytical (your world) | Transactional (this) |
|---|---|
| Denormalised, wide tables | Normalised — each fact in one place |
| Integrity cleaned up on read / in dbt | Integrity enforced at **write time** by constraints |
| Big scans, aggregations | Tiny, selective point reads and writes |
| Append-mostly, immutable history | Small, hot, frequently **mutated** rows |
| Eventual consistency is fine | **ACID** — a booking is correct the instant it commits |
| Partitioning/clustering for scan speed | Indexes for selective lookups; constraints for correctness |
| "Wrong number → fix the pipeline" | "Wrong number → double-booked a customer" |

The mental move is: **push correctness into the database as constraints, not into application code.** In analytics a bad row is a data-quality ticket. Here a bad row is a unit that's promised to two customers on the same weekend. The schema should make that *impossible to insert*, not merely unlikely.

---

## 2. Where this sits (the system-of-record boundary)

Two databases, two jobs — this connects to the agent architecture:

- **Transactional DB (this, Postgres):** the live **system of record** for operations. The action-taking agents (Booking, Payments, Dispatch) write here, through your app/API. Small, fast, always consistent.
- **Warehouse (Snowflake / Fabric):** the **brain**. Forecasting, dynamic pricing, the NL cockpit read from a copy of this data. Analytical agents never touch the live DB — they'd add load and risk to your transactional path.

Data flows one way for analytics: OLTP → warehouse (Section 7). Keep the live DB lean; let the warehouse be big.

---

## 3. The schema at a glance

Six core tables plus an event log:

- **customers** — who hires (B2C and B2B), with GDPR consent flags.
- **units** — the asset register: spec, purchase cost, PAT status, current state.
- **hires** — the order header: reference, customer, status, totals.
- **hire_units** — line items: *one unit, one time window*. This is where the magic constraint lives.
- **deliveries** — drop-off / collection jobs, route order, condition photos.
- **payments** — deposits, balances, refunds, damage charges (Stripe refs).
- **outbox_events** — domain events emitted for the warehouse feed.

`hires` → `hire_units` (header/lines) is deliberate: a B2B order for five units is one hire with five lines, so quoting, invoicing and delivery group naturally. For a bare MVP you *could* collapse to one-unit-per-booking, but you'll want lines the moment an office rents three at once — build it now.

---

## 4. The one thing to get exactly right: no double-bookings

This is the crown jewel and the thing OLAP experience doesn't prepare you for. The naïve approach — *check availability in app code, then insert* — has a classic race condition: two customers hit "book" on the last unit within the same millisecond, both checks pass, both inserts succeed, you've oversold. Locking your way out of that by hand is fiddly and error-prone.

Postgres solves it declaratively with an **exclusion constraint**:

```sql
constraint no_double_booking
  exclude using gist (unit_id with =, period with &&)
  where (status <> 'cancelled')
```

Read it as: *"reject any new line where the `unit_id` equals an existing line's unit_id **and** the time `period` overlaps (`&&`) it"* — ignoring cancelled lines. The database enforces this atomically across concurrent transactions. Two simultaneous bookings for the same unit and overlapping dates: one commits, the other fails with `SQLSTATE 23P01`, and its whole transaction rolls back. No app-level locking, no oversell, ever.

Three things make it work:
- **`tstzrange` periods** — you store the hire window as a range, not two loose timestamps, so overlap is a first-class operation (`&&`).
- **`btree_gist` extension** — lets a GiST index mix `=` on the `unit_id` with `&&` on the range in one constraint.
- **the partial `where`** — cancelled lines are excluded, so freeing a booking makes the slot available again.

Your booking logic then becomes trivially safe: just insert, and catch the exclusion violation to offer the next free unit. (Example in `AGR-schema.sql`.)

---

## 5. Money, state and integrity

A few OLTP habits worth stating explicitly:

- **Money is never a float.** Use `numeric(10,2)` (exact decimal) or integer pence — never `float`/`double`, which can't represent 0.10 exactly. The schema uses `numeric`.
- **State is an enum, and transitions are rules.** `unit_status` and `hire_status` are enums, so the DB rejects a typo'd status. If you want to forbid illegal jumps (e.g. `quote → completed` skipping `out`), add a small `before update` trigger — see §10.
- **Constraints carry the invariants:** foreign keys everywhere (Postgres does *not* auto-index them — the schema adds those indexes), `check` constraints for non-negative money and valid periods, `not null` discipline, and unique natural keys (`asset_tag`, `reference`, one email per customer).
- **`updated_at` via trigger**, not app code, so it's always right regardless of who writes.

The result: a large class of "impossible" business states simply can't be persisted.

---

## 6. Asking "what's free?"

The availability query is the practical payoff of modelling periods as ranges — find every AC unit with no overlapping live booking:

```sql
select u.*
from units u
where u.unit_type = 'portable_ac'
  and u.status <> 'retired'
  and not exists (
    select 1 from hire_units hu
    where hu.unit_id = u.id
      and hu.status <> 'cancelled'
      and hu.period && tstzrange($1, $2, '[)')   -- requested window
  )
order by u.asset_tag;
```

The GiST index on `period` makes the overlap check fast. This same query backs the Enquiry & Quote agent's "is it available?" tool.

---

## 7. Feeding the warehouse (keep OLTP lean)

Three options, cheapest first:

1. **Batch export (MVP):** nightly dump of changed rows to Snowflake/Fabric. Fine until you have real volume. Zero moving parts.
2. **Transactional outbox (recommended):** write a row to `outbox_events` in the *same transaction* as each state change, then a small worker streams unpublished events to the warehouse. Gives you a clean, ordered event history — exactly the dataset your forecasting agents want.
3. **Logical replication / native mirroring:** Postgres logical replication into a streaming connector (Airbyte/Estuary/Fivetran), or **Fabric's native Postgres mirroring** / Snowpipe Streaming for near-real-time. Adopt when latency matters.

Whichever you pick: analytics reads the warehouse copy, never the live DB.

---

## 8. Stack & hosting

For a solo builder who wants to move fast, my recommendation is **Supabase** (managed Postgres):
- Full Postgres — every feature above works, including `btree_gist` and exclusion constraints.
- Bundled **auth** (a customer portal later), auto-generated **REST/realtime** APIs, **object storage** for those delivery condition photos, and **row-level security** — all the scaffolding a solo dev would otherwise hand-build.
- Generous free tier; cheap Pro. No standing capacity cost.

Alternatives: **Neon** (serverless Postgres with branching — great if you'll build your own API layer and want DB-per-preview); **RDS / Cloud SQL** if you want cloud-native and don't mind more ops. Any of them run `AGR-schema.sql` unchanged.

---

## 9. Build sequence

- **MVP:** `customers`, `units`, `hires`, `hire_units` (with the exclusion constraint), `payments`. Enough to take bookings and deposits safely.
- **v2:** `deliveries` + condition photos, `outbox_events`, the `updated_at` triggers, status-transition guard.
- **v3:** the CDC pipeline to Snowflake/Fabric — then point the analytical agents at the warehouse.

Ship the MVP and take a real booking before building v2.

---

## 10. Optional hardening (later)

- **Status-transition trigger** — enforce the legal state machine:

  ```sql
  create or replace function check_hire_transition() returns trigger as $$
  begin
    if old.status = 'completed' and new.status <> 'completed' then
      raise exception 'cannot move a completed hire back to %', new.status;
    end if;
    -- ...encode the rest of your allowed transitions here...
    return new;
  end;
  $$ language plpgsql;
  ```

- **Soft deletes** — add `archived_at timestamptz` instead of deleting rows, so history survives for the warehouse.
- **Row-level security** — essential before you expose a customer portal (customers see only their own hires).
- **Idempotency keys** on payment writes — so a retried Stripe webhook can't double-charge (the unique `provider_ref` index is your first line of defence here).

---

*`AGR-schema.sql` is runnable as-is on Postgres 13+. Next natural step: I can write the Enquiry & Quote agent's booking flow against this schema — the availability tool, the safe-insert with exclusion-violation handling, and the quote calculation off the duration curve.*
