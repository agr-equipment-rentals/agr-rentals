# AGR Rentals — AI Agent Operations Architecture

*How a Head of Data runs an equipment-rental business where the agents do the admin and you do the deciding.*

---

## 0. The principle

Most hire firms run on phone calls, a diary, and generic rental software. Your edge isn't "we use AI" — it's that **AGR runs on a single, clean data model with autonomous agents on top**, so you operate a bigger fleet, price smarter, and spend near-zero time on admin. The warehouse is the brain; the agents are hands; you are the approver.

One rule that keeps this sane: **agents read freely, propose constantly, and only *act* within guardrails — anything touching money, legal, or a buy decision waits for your tap.**

---

## 1. The data foundation (your home turf)

Everything hangs off one governed data model. Whether you build it in **Snowflake** or **Microsoft Fabric (OneLake)**, the core entities are the same:

- **units** — asset register: type, BTU/spec, purchase cost, PAT/inspection status & date, current location/status (available / on-hire / cleaning / repair).
- **customers** — contact, type (B2C/B2B), history, lifetime value, GDPR consent flags.
- **hires** — booking: unit(s), customer, start/end, duration tier, quoted price, deposit, status.
- **deliveries** — job: hire, address, slot, route, driver, out/return photos.
- **payments** — deposits, invoices, settlements, refunds.
- **availability** — derived: which units are free, when, where.
- **signals** — external feeds: Met Office forecast, local events, competitor prices, web enquiries, reviews.

Every booking, delivery, return, and payment writes an event to this model. That event stream is the moat — it's the dataset almost no small competitor ever builds, and it's what makes forecasting and dynamic pricing possible later.

---

## 2. The agent roster (what actually does the admin)

Think of these as specialised workers, each with a narrow job, a set of tools, and a guardrail on what it can do autonomously.

| Agent | Job | Acts autonomously? |
|---|---|---|
| **Enquiry & Quote** | Answers web-chat / email / WhatsApp / voice, checks live availability, applies the duration curve + dynamic price, returns a quote | Yes (within price floor) |
| **Booking & Payments** | Generates contract & T&Cs, takes deposit via Stripe, slots the calendar | Yes; refunds → you |
| **Scheduling & Dispatch** | Optimises the day's delivery/collection route around Bristol, sends your run list to your phone | Yes |
| **Comms** | Confirmations, reminders, return prompts, review requests, re-hire nudges | Yes |
| **Finance** | Invoicing, reconciliation, payment chasing, bookkeeping/VAT-ready feed | Yes; write-offs → you |
| **Inventory & Maintenance** | Tracks utilisation, flags units due PAT/service, recommends what/when to buy, redistributes stock | Proposes; you approve buys |
| **Demand & Pricing** | Ingests forecast + bookings, predicts spikes by area/week, sets dynamic prices, alerts you to pre-position stock before a heatwave | Proposes prices; you set guardrails |
| **Marketing** | Local SEO content, Google Business updates, targeted B2B outreach (offices/server rooms) | Drafts; you approve sends |

The first two rows plus **Comms** carry ~80% of the admin load — build those first.

---

## 3. Orchestration & platform choice

Both your platforms are now genuinely agent-native (this matured a lot in 2026), so either works. Pick **one backbone** and commit.

### If you go Snowflake
- **Cortex Agents** is a managed agentic platform: it plans multi-step work, calls tools via **MCP** (so it can reach Stripe, Gmail, Google Calendar, your booking app), and runs Python in a sandbox — without you hand-building an orchestration loop. It's the action-taking layer.
- **Cortex Analyst** handles natural-language → SQL over your semantic model; **Cortex Search** does retrieval over unstructured stuff (emails, T&Cs, reviews).
- **Snowflake Intelligence / CoWork** gives you a natural-language cockpit to *ask the business questions and trigger actions* — effectively your oversight console.
- **Streams & Tasks** process the event stream; **Snowpark** for custom logic; **Cortex ML / forecasting functions** for demand.
- Governance, guardrails, and cost budgets are built in — useful when agents can spend money. Billing is pay-per-use credits, so it scales down cheaply early.

### If you go Fabric
- **OneLake** is the store; **Fabric Data Agents** (GA) give governed natural-language analytics over your warehouse/lakehouse/semantic model — and now support **service-principal auth**, so backend automations can call them without you logged in.
- Fabric Data Agents are **read-focused**, so for the *action-taking* agents you wire them as a data/context tool into a **Copilot Studio** or **Microsoft Foundry** orchestrator agent that does the quoting/booking/dispatch.
- **Fabric IQ** (semantic + ontology layer) gives agents shared business context; **Real-Time Intelligence / Eventhouse** handles the event stream; **Data Activator** fires triggers/alerts; **Power BI** is your oversight dashboard.
- Note: Fabric needs a paid **F2+ capacity**, so there's a standing cost from day one — weigh that against Snowflake's pay-per-use at tiny scale.

### My recommendation
Snowflake's Cortex Agents are slightly more **action-native** and cheaper at micro-scale, so it's the marginally better fit for a lean start. Choose Fabric if you'd rather live in the Microsoft ecosystem (Power BI cockpit, M365/Copilot, tight Office integration). Either way:

**Don't run your live transactional path through the warehouse on day one.** Keep a cheap operational core — a booking web app, a small Postgres, Stripe — handling real-time customer actions, and stream that data into Snowflake/Fabric as the analytics-and-agent brain. That keeps costs trivial early while you build the data asset. Migrate more onto the platform as volume justifies it.

---

## 4. The oversight model ("me overseeing")

Your limited hours go to **decisions and exceptions**, never to admin. Two surfaces:

1. **A daily digest** (morning): yesterday's hires/revenue, today's delivery run, cash position, anything the agents flagged.
2. **An approvals inbox** (your phone): refunds, damage disputes, large/non-standard quotes, buy recommendations, marketing sends. Tap to approve/reject; the agent executes.

Guardrails do the rest: agents auto-execute below thresholds (e.g. quotes above the price floor, deposits, standard comms) and escalate above them. You tune the thresholds up as trust builds — that's how the time cost keeps falling even as the fleet grows to 30–50 units.

---

## 5. Build sequence (resist the urge to build it all first)

The failure mode for a data leader is a beautiful platform and no customers. Sequence it so revenue and data come first, sophistication second.

- **Phase 0 (weeks 1–4):** booking web page + Stripe deposits + one warehouse table + one automation (booking → confirmation + calendar). No agents yet. Get real bookings.
- **Phase 1 (once bookings flow):** Enquiry & Quote agent + Comms agent. This kills most of the admin immediately — highest ROI.
- **Phase 2:** Scheduling & Dispatch + Finance agents. Now the operational day runs itself.
- **Phase 3 (after ~1–2 seasons of data):** Demand & Pricing + Inventory agents. These *need* history to be any good — which is exactly why you've been logging every event since Phase 0.
- **Phase 4:** Marketing agent + full orchestration + the natural-language cockpit. This is the "runs a national fleet with a tiny team" endgame.

Each phase should pay for itself in time saved or revenue gained before you start the next.

---

## 6. Why this is a real competitive advantage

- **Forecasting:** AC demand is weather-driven. Ingesting Met Office forecasts to buy and pre-position stock *ahead* of a heatwave — instead of scrambling during one — is a genuine edge, and it's squarely your skillset.
- **Dynamic pricing:** the duration curve already varies £32–£99/week; layering yield management (weather, utilisation, competitor rates) on top captures margin most one-van operators leave on the table.
- **Operating leverage:** autonomous admin means fleet size isn't capped by your admin hours. That's what lets a part-time operation credibly aim at national scale.
- **The data asset compounds:** every hire makes the forecasting and pricing sharper. Incumbents running on phone-and-paper can't catch up on a dataset they never collected.

Your 12 years + Head-of-Data toolkit is the rare ingredient here. This is the part of the moat competitors can't buy off the shelf.

---

## 7. Guardrails & honest risks

- **Don't let the fun tech become procrastination.** The business is won on getting customers and moving boxes. Ship Phase 0 before building agents.
- **Human-in-the-loop on money & legal, always.** A mis-quote or double-booking erodes trust fast; keep refunds, disputes, and buys behind your approval.
- **GDPR / data protection.** You'll hold customer PII — register with the ICO (~£40–£60/yr for most small businesses), get consent flags into the data model from day one, and keep the warehouse access governed. Both platforms' governance features help here.
- **Reliability & cost caps.** Set spend budgets on the agent platform; add a fallback so a failed agent routes an enquiry to you rather than dropping it.
- **Physical ≠ digital.** Agents don't clean, deliver, or repair. At 30 units that physical load needs a part-time driver/handler (already in the model's Year-2 overhead).

---

*Draft v1 — pair this with the financial model. Tell me which agent to spec out in detail first (I'd suggest Enquiry & Quote), and I can sketch its tools, prompts, data contracts, and the guardrail thresholds.*
