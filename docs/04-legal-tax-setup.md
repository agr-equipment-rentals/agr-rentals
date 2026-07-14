# AGR Rentals — Legal, Tax & Business Setup

*The unglamorous but essential layer. UK-specific, ordered by when you need it. This is general information, not legal, tax or accounting advice — confirm specifics with a solicitor and an accountant before trading.*

---

## Do-before-first-customer checklist

These are the items that genuinely need to be in place before money changes hands. None is expensive.

1. **Register as a sole trader** with HMRC for Self Assessment (free).
2. **Public liability insurance** (essential; B2B clients often require proof).
3. **Register with the ICO** for data protection (~£40–£60/yr) — legally required once you hold customer data.
4. **A written hire agreement / T&Cs** the customer accepts at booking.
5. **A separate business bank account.**
6. **PAT / electrical safety records** for every unit (documented visual inspection before first hire).

Everything below expands on these plus what comes later.

---

## 1. Business structure

**Start as a sole trader.** It's the simplest and cheapest way to begin: you register for Self Assessment with HMRC (no fee), keep records, and file a tax return each year. You and the business are legally the same person — simple, but it means personal liability.

**Move to a limited company later**, once turnover and risk grow, or when a Ltd's credibility and limited liability start to matter for B2B work. Incorporation via Companies House is ~£50 online. A Ltd separates your personal assets from the business and can be more tax-efficient at higher profits — an accountant will tell you when the crossover makes sense.

**Register the trading name** informally now (you're using "AGR Rentals"); check it isn't already trademarked, and consider a trademark later if the brand becomes valuable.

---

## 2. Tax

- **Self Assessment:** as a sole trader you report AGR's profit on your personal tax return. Because you're employed (Head of Data) as well, this is additional income taxed at your marginal rate — set aside a portion of every profit for the tax bill so it never surprises you.
- **Keep clean digital records** from day one: income, expenses, mileage, asset purchases. This also feeds the warehouse later.
- **Making Tax Digital (MTD) for Income Tax** is arriving for the self-employed from April 2026, phased by income level (highest earners first). Your AGR income alone is well under the first threshold initially, so you likely aren't caught yet — but keeping digital records now means you're ready when it applies. Budget ~£15–£40/month for MTD-compatible bookkeeping software when the time comes (or use it sooner — it makes Self Assessment easier anyway).
- **VAT — not yet.** You must register only once taxable turnover exceeds **£90,000 in any rolling 12-month period** (deregistration threshold £88,000; unchanged since April 2024). Your model's first two years sit well below this, so it's not an immediate concern — **but check your rolling 12-month total at the end of every month**, because the test is a moving window, not a tax year, and late registration carries penalties plus backdated VAT.
- **Voluntary VAT registration** is worth a conversation with your accountant if you go heavily B2B or buy a lot of equipment: it lets you reclaim VAT on unit purchases and looks more established to commercial clients — but it means adding 20% to consumer prices, which hurts in B2C. Likely a "later" decision.
- **Capital allowances:** the units you buy are business assets — you can usually offset their cost against profit (Annual Investment Allowance). Your accountant will handle this; keep every purchase invoice.

---

## 3. Insurance

- **Public liability** — essential. Covers injury or property damage linked to your business or equipment. Commercial clients frequently ask for evidence before hiring.
- **Product liability** — often bundled with public liability; covers harm caused by a product you supply.
- **Employers' liability** — legally compulsory *only if you take on staff* (e.g. the Year-2 part-time driver). Not needed while it's just you.
- **Stock / goods-in-transit / tool cover** — protects the fleet itself against theft, loss or damage in storage and in the van. Worth it once the fleet has real value.
- **Insurers can refuse claims** if you can't show electrical-safety records (see §5), so keep them.

---

## 4. Data protection (GDPR / ICO)

You'll hold customer personal data (names, addresses, contact details, payment references), so:

- **Register with the ICO** and pay the annual data protection fee (~£40–£60 for a small business). This is a legal requirement, not optional.
- **Lawful basis & consent:** your schema already has `marketing_consent` and `consent_at` fields — populate them. Only send marketing to people who opted in.
- **Publish a privacy policy** on your website/booking page explaining what you collect, why, and how long you keep it.
- **Security & retention:** keep data access governed (Supabase RLS when you expose a portal), and don't keep personal data longer than you need it.
- **Data processors:** Supabase, Stripe, your BSP etc. process data on your behalf — note them in your privacy policy.

---

## 5. Electrical safety (you hire out electrical goods)

- You are responsible for the safety of equipment you hire out, under the **Electricity at Work Regulations 1989** and **PUWER 1998**.
- **PAT testing** isn't named in law but is the recognised way to evidence compliance. **New units** need a documented **visual inspection** before first hire; formal testing follows on a schedule. Your `units` table already has `pat_tested_on` / `pat_next_due` — use them.
- **Keep the records.** Beyond compliance, insurers may reject claims without them.
- Provide clear operating instructions with each unit; log faults and take units out of service (`status = 'repair'`) when needed.

---

## 6. The hire contract & consumer rights

Every hire needs written terms the customer agrees to at booking. Key clauses to cover:

- **Parties, unit(s), hire period, price** and what's included (delivery, collection).
- **Deposit** — amount, what it covers, when it's returned.
- **Damage, loss & liability** — customer responsibility for the unit while on hire; charges for damage or non-return (your `payments` table has a `damage_charge` type ready).
- **Late return** — fees for keeping a unit beyond the agreed period.
- **Cancellation & refunds.**
- **Your liability limits** and safe-use responsibilities.

Consumer-facing rules you must respect for B2C hires:

- **Consumer Rights Act 2015** — goods/services must be as described, fit for purpose, and of satisfactory quality; terms must be fair.
- **Consumer Contracts Regulations 2013** — for online/distance bookings you must give clear pre-contract information and, generally, a **14-day cancellation right** (with specific exceptions for services already begun with the customer's consent — get the wording right).

Start from a solicitor-reviewed template rather than writing from scratch; a hire-specific template plus a short review is inexpensive and protects you. Present the T&Cs at checkout and record acceptance.

---

## 7. Payments & records

- **Stripe** for deposits and payments — keep it as the one money-touching flow that stays behind your approval (per the agent architecture). Stripe handles card data so you never store it.
- **Keep every invoice and receipt** — for tax, capital allowances, and any insurance claim.
- **Reconcile** card settlements against bookings (the Finance agent's job later).

---

## Quick reference: likely early costs

| Item | Rough cost | When |
|---|---|---|
| Sole trader registration (HMRC) | Free | Now |
| ICO data protection fee | ~£40–£60 / yr | Before holding customer data |
| Public liability insurance | ~£100–£200 / yr | Before first hire |
| Hire T&Cs template + review | Low one-off | Before first hire |
| Business bank account | Free–low | Now |
| MTD bookkeeping software | ~£15–£40 / mo | When MTD applies (or sooner) |
| Ltd incorporation (later) | ~£50 | When you convert |

---

*Not legal, tax or accounting advice. The figures and rules here are current at time of writing but change — confirm your position with HMRC, the ICO, an accountant, and a solicitor before relying on any of it.*
