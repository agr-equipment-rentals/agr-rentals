-- =====================================================================
-- AGR Rentals — transactional (OLTP) schema for PostgreSQL 13+
-- Run once on a fresh database:  psql "$DATABASE_URL" -f AGR-schema.sql
-- Requires btree_gist (for the unit double-booking guard).
-- =====================================================================

begin;

create extension if not exists btree_gist;
-- gen_random_uuid() is built into PostgreSQL 13+.
-- On older versions:  create extension if not exists pgcrypto;

-- ---------- enumerated types ----------
create type customer_type   as enum ('b2c','b2b');
create type unit_type       as enum ('portable_ac','dehumidifier','heater','air_purifier','other');
create type unit_status     as enum ('available','on_hire','cleaning','repair','retired');
create type hire_status     as enum ('quote','confirmed','out','returned','completed','cancelled');
create type line_status     as enum ('reserved','out','returned','cancelled');
create type delivery_kind   as enum ('dropoff','collection');
create type delivery_status as enum ('scheduled','en_route','done','failed');
create type payment_type    as enum ('deposit','balance','refund','damage_charge');
create type payment_status  as enum ('pending','succeeded','failed','refunded');

-- ---------- shared updated_at trigger ----------
create or replace function set_updated_at() returns trigger as $$
begin
  new.updated_at := now();
  return new;
end;
$$ language plpgsql;

-- ---------- customers ----------
create table customers (
  id                uuid primary key default gen_random_uuid(),
  type              customer_type not null default 'b2c',
  full_name         text not null,
  company_name      text,
  email             text,
  phone             text,
  address_line1     text,
  address_line2     text,
  city              text,
  postcode          text,
  marketing_consent boolean not null default false,
  consent_at        timestamptz,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  constraint email_or_phone check (email is not null or phone is not null)
);
create unique index customers_email_key on customers (lower(email)) where email is not null;
create trigger trg_customers_updated before update on customers
  for each row execute function set_updated_at();

-- ---------- units (asset register) ----------
create table units (
  id            uuid primary key default gen_random_uuid(),
  asset_tag     text not null unique,               -- e.g. 'AC-001'
  unit_type     unit_type not null,
  model         text,
  btu           integer,
  spec          jsonb not null default '{}',
  purchase_cost numeric(10,2),
  purchased_on  date,
  status        unit_status not null default 'available',
  pat_tested_on date,
  pat_next_due  date,
  home_location text default 'Thornbury depot',
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  constraint btu_positive check (btu is null or btu > 0),
  constraint cost_nonneg  check (purchase_cost is null or purchase_cost >= 0)
);
create index units_status_idx on units (status);
create index units_type_idx   on units (unit_type);
create trigger trg_units_updated before update on units
  for each row execute function set_updated_at();

-- ---------- hires (order header) ----------
create sequence hire_ref_seq;
create table hires (
  id             uuid primary key default gen_random_uuid(),
  reference      text not null unique
                   default 'AGR-' || to_char(now(),'YYYY') || '-'
                           || lpad(nextval('hire_ref_seq')::text, 5, '0'),
  customer_id    uuid not null references customers(id),
  status         hire_status not null default 'quote',
  quoted_total   numeric(10,2) not null default 0,
  deposit_amount numeric(10,2) not null default 0,
  notes          text,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  constraint totals_nonneg check (quoted_total >= 0 and deposit_amount >= 0)
);
create index hires_customer_idx on hires (customer_id);
create index hires_status_idx   on hires (status);
create trigger trg_hires_updated before update on hires
  for each row execute function set_updated_at();

-- ---------- hire_units (line items: one unit booked for one period) ----------
create table hire_units (
  id          uuid primary key default gen_random_uuid(),
  hire_id     uuid not null references hires(id) on delete cascade,
  unit_id     uuid not null references units(id),
  period      tstzrange not null,                   -- the on-hire window [start, end)
  weekly_rate numeric(10,2) not null,               -- exact decimal money, never float
  line_total  numeric(10,2) not null default 0,
  status      line_status not null default 'reserved',
  created_at  timestamptz not null default now(),
  constraint rate_nonneg  check (weekly_rate >= 0),
  constraint total_nonneg check (line_total >= 0),
  constraint period_valid check (
     not isempty(period) and lower(period) is not null and upper(period) is not null),
  -- ===== THE DOUBLE-BOOKING GUARD =====
  -- No two live lines for the same unit may overlap in time. The database
  -- enforces this atomically, so two simultaneous bookings can never both win.
  constraint no_double_booking
    exclude using gist (unit_id with =, period with &&)
    where (status <> 'cancelled')
);
create index hire_units_hire_idx   on hire_units (hire_id);
create index hire_units_unit_idx   on hire_units (unit_id);
create index hire_units_period_idx on hire_units using gist (period);

-- ---------- deliveries ----------
create table deliveries (
  id            uuid primary key default gen_random_uuid(),
  hire_id       uuid not null references hires(id) on delete cascade,
  kind          delivery_kind not null,
  scheduled_for timestamptz not null,
  status        delivery_status not null default 'scheduled',
  address_line1 text,
  city          text,
  postcode      text,
  route_seq     integer,                            -- ordering within the day's run
  photo_url     text,                               -- out/return condition photo (object storage)
  completed_at  timestamptz,
  notes         text,
  created_at    timestamptz not null default now()
);
create index deliveries_hire_idx  on deliveries (hire_id);
create index deliveries_sched_idx on deliveries (scheduled_for);

-- ---------- payments ----------
create table payments (
  id           uuid primary key default gen_random_uuid(),
  hire_id      uuid not null references hires(id),
  type         payment_type not null,
  amount       numeric(10,2) not null,              -- positive magnitude; refunds use type='refund'
  status       payment_status not null default 'pending',
  provider     text default 'stripe',
  provider_ref text,                                -- e.g. Stripe PaymentIntent id
  created_at   timestamptz not null default now(),
  constraint amount_positive check (amount > 0)
);
create index payments_hire_idx on payments (hire_id);
create unique index payments_provider_ref_key on payments (provider_ref)
  where provider_ref is not null;

-- ---------- transactional outbox (feeds the analytics warehouse) ----------
-- Write a domain event here in the SAME transaction as the state change,
-- then stream unpublished rows to Snowflake / Fabric. Keeps OLTP the system
-- of record and the warehouse an eventually-consistent read copy.
create table outbox_events (
  id          bigint generated always as identity primary key,
  occurred_at timestamptz not null default now(),
  entity_type text not null,        -- 'hire' | 'unit' | 'payment' | ...
  entity_id   uuid  not null,
  event_type  text not null,        -- 'hire.confirmed' | 'unit.status_changed' | ...
  payload     jsonb not null default '{}',
  published   boolean not null default false
);
create index outbox_unpublished_idx on outbox_events (occurred_at) where not published;

commit;

-- =====================================================================
-- USEFUL QUERIES (not part of the schema — for reference)
-- =====================================================================

-- Which portable-AC units are FREE for a requested window?
--   select u.*
--   from units u
--   where u.unit_type = 'portable_ac'
--     and u.status <> 'retired'
--     and not exists (
--       select 1 from hire_units hu
--       where hu.unit_id = u.id
--         and hu.status <> 'cancelled'
--         and hu.period && tstzrange($1, $2, '[)')
--     )
--   order by u.asset_tag;

-- Book safely — no app-level locking needed. If another booking grabbed the
-- unit first, the exclusion constraint raises SQLSTATE 23P01 and the whole
-- transaction rolls back; catch it and offer the next free unit.
--   begin;
--     insert into hires (customer_id, status) values ($cust, 'confirmed')
--       returning id;                       -- -> $hire
--     insert into hire_units (hire_id, unit_id, period, weekly_rate)
--       values ($hire, $unit, tstzrange($start, $end, '[)'), $rate);
--   commit;
