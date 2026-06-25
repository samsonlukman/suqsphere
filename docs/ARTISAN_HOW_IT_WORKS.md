# SuqSphere Artisan — How It Works

**Version:** 1.1 · **Platform:** suqsphere.com/artisan · **Mobile:** Hire / Artisans tab

---

## Overview

SuqSphere Artisan connects clients with on-site experts (plumbers, electricians, tailors, etc.). Pricing is **negotiated per job** — the expert quotes after understanding the work, not via hourly rates.

SuqSphere earns a **5% platform fee** on completed payments. Clients pay the agreed job price **plus** the fee from their **SuqSphere wallet** (Embedly virtual account).

---

## Roles

| Role | Who | Main actions |
|------|-----|--------------|
| **Client** | Anyone booking an expert | Request job → accept quote → pay → release payment |
| **Expert** | Verified artisan profile | Review job → send quote → start work → mark complete |
| **Platform** | SuqSphere | Holds escrow, collects 5% fee, supports disputes |

---

## Job lifecycle

```
1. REQUESTED      Client books expert (optional budget estimate)
       ↓
2. QUOTED         Expert sends price (full job or inspection fee)
       ↓
3. AWAITING PAY   Client accepts quote
       ↓
4. CONFIRMED      Client pays from SuqSphere wallet — funds held in escrow
       ↓
5. IN PROGRESS    Expert starts on-site work (only after payment)
       ↓
6. COMPLETED      Expert marks done → client releases payment
```

**Rule:** Experts cannot start a job until the client has paid the accepted quote into escrow.

---

## Step-by-step

### 1. Client requests a job

- Browse experts (map, filters, distance).
- Tap **Book** and describe the work, location, and schedule.
- **Estimated budget** is optional — it helps the expert but is **not** the final price.

### 2. Expert reviews & quotes

- Expert sees the booking in their dashboard.
- Uses **job chat** to ask questions (separate from social DMs).
- Sends a **quote**:
  - **Full job quote** — total price for the work.
  - **Inspection fee** — call-out / visit fee when price depends on on-site assessment.

Quotes expire after **7 days** if not accepted.

### 3. Client accepts quote

- Client reviews amount, notes, and fee breakdown:
  - Agreed job price: e.g. ₦20,000
  - Platform fee (5%): ₦1,000
  - **Total to pay: ₦21,000**
- Client taps **Accept quote** or **Decline**.

### 4. Client pays (SuqSphere wallet escrow)

- Payment amount is **locked** to the accepted quote + fee.
- Funds move from the client's **wallet** to the platform escrow hub (held until release).
- Expert can start once payment confirms.

### 5. Expert starts work

- After payment confirms, expert taps **Start job**.
- Expert travels on-site and completes the work.

### 6. Completion & release

- Expert marks job **Completed**.
- Client inspects the work.
- Client taps **Release payment** → expert receives the **agreed job price**; SuqSphere keeps the **5% fee**.

If there is a dispute, funds remain in escrow until resolved.

---

## Money flow

| Item | Example (₦20,000 job) |
|------|------------------------|
| Expert quote | ₦20,000 |
| Platform fee (5%) | ₦1,000 |
| Client pays | ₦21,000 |
| Held in escrow | ₦21,000 |
| Expert receives on release | ₦20,000 |
| SuqSphere keeps | ₦1,000 |

**Fee is on top of the quote** — the expert receives the full amount they quoted.

---

## On-site jobs & avoiding offline payment

Most artisan jobs are on-site. To protect clients and ensure platform fees:

1. **Pay before work starts** — enforced in the app.
2. **Escrow** — client control until satisfied.
3. **Reviews** — tied to paid-through-app jobs.
4. **Terms** — off-platform payment voids escrow protection and dispute support.

For jobs needing a site visit first, experts can send an **inspection fee** quote, then a **full job quote** after assessment.

---

## API endpoints (reference)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/artisan/book/` | Client creates booking |
| GET/POST | `/api/artisan/jobs/{id}/quotes/` | List / send quotes |
| POST | `/api/artisan/jobs/{id}/quotes/{quote_id}/action/` | Accept / reject quote |
| POST | `/api/artisan/payments/initialize/` | Pay from client wallet into escrow |
| POST | `/api/artisan/payments/verify/` | Check wallet payment status |
| PATCH | `/api/artisan/jobs/{id}/status/` | Start / complete / cancel job |
| POST | `/api/artisan/payments/release/` | Release to expert wallet or refund client |

---

## Demo accounts

| Field | Value |
|-------|-------|
| Expert usernames | `demo_artisan_1` … `demo_artisan_10` |
| Password | `DemoPass123!` |

---

## Support

- Disputes: contact SuqSphere support with job ID.
- Paystack issues: N/A — payments use SuqSphere wallet (Embedly).
- Production requires `EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER` for escrow hub.

---

*© SuqSphere — Artisan marketplace documentation*
