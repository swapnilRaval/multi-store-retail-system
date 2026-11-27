# Brightleaf Multi-Store Retail Operations Platform
## Technical Architecture & Executive Summary

---

### 1. Executive & System Architecture Overview

The **Brightleaf Multi-Store Retail Operations Platform** is an enterprise-grade operational backbone designed to bridge decentralized, semi-connected grocery store edge hubs with centralized cloud analytics and pricing control. It coordinates two distinct physical retail environments:
- **BL01 (Ridgefield)**: Running legacy edge POS software emitting XML v2 format transaction streams.
- **BL02 (Downtown)**: Running modern edge POS software emitting JSON v3 format transaction streams.

```
                          ┌───────────────────────────────────────────────┐
                          │               CENTRAL CLOUD                   │
                          │                                               │
                          │   ┌───────────────────────────────────────┐   │
                          │   │       FastAPI REST Service            │   │
                          │   │  (26 Endpoints, OpenAPI Spec, Auth)   │   │
                          │   └───────────────────▲───────────────────┘   │
                          │                       │                       │
┌──────────────────┐      │   ┌───────────────────▼───────────────────┐   │      ┌──────────────────┐
│   Vite + React   │◄────►│   │      PostgreSQL 15 Database           │   │      │ Claude Sonnet    │
│  CRM Dashboard   │      │   │  (20 Tables, Exact NUMERIC Precision) │   │◄────►│ Vision + Tools   │
│  (Dark / Light)  │      │   └───────────────────▲───────────────────┘   │      │ (Zero-Math/SQL)  │
└──────────────────┘      │                       │                       │      └──────────────────┘
                          │   ┌───────────────────┴───────────────────┐   │
                          │   │       Ingestion Worker Daemon         │   │
                          │   │  (Dual-Loop Watchdog + Safety Poller) │   │
                          │   └───────────────────▲───────────────────┘   │
                          └───────────────────────┼───────────────────────┘
                                                  │
                            Non-Mutating Hub File Boundary (outbox / inbox)
                                                  │
                 ┌────────────────────────────────┴──────────────────────────────┐
                 ▼                                                               ▼
   ┌───────────────────────────┐                                   ┌───────────────────────────┐
   │    STORE BL01 EDGE HUB    │                                   │    STORE BL02 EDGE HUB    │
   │   - Outbox: XML v2 TLOGs  │                                   │   - Outbox: JSON v3 TLOGs │
   │   - Inbox: Price Sync     │                                   │   - Inbox: Price Sync     │
   └───────────────────────────┘                                   └───────────────────────────┘
```

#### Core Ingestion & Exchange Principles
1. **Strictly Non-Mutating Outbox**: The platform never deletes, renames, moves, or touches files in edge `outbox/` directories. Hub edge state is treated as an immutable ledger.
2. **Two-Level Deduplication**:
   - *Level 1 (File Level)*: Streaming SHA-256 content hashing in `processed_files` guarantees that re-emitted files (even with identical or modified filenames) are rejected before DB parsing.
   - *Level 2 (Transaction Level)*: Composite unique natural keys `(store_id, sequence_no)` in `transactions` enforce idempotency across overlapping batch emission windows.
3. **Atomic Inbox Synchronization**: Price changes dispatched to store hubs are written using atomic `.tmp` file creation followed by `os.replace` to prevent race conditions during hub file pickup.
4. **Resilient Quarantine**: Corrupted, truncated, or unparseable files are recorded in `quarantined_files` with stack traces and forensic metadata without halting the worker pipeline.

---

### 2. Zero-LLM Math & Zero-LLM SQL Implementation

To guarantee financial and data integrity, the system strictly enforces two non-negotiable architectural guardrails across all AI features (Claude Sonnet integration):

#### Guardrail 1: Zero-LLM Arithmetic
*The LLM is strictly prohibited from computing or formatting any numbers stored in the database or displayed to financial operators.*
- In **Module 5A (Invoice Capture)**:
  - Claude's vision model extracts raw textual line items, descriptions, printed quantities, and costs into a strict Pydantic model (`RawInvoiceExtraction`).
  - Code-side Python `Decimal` logic immediately executes rigorous validation formulas:
    $$\text{line\_total} = \text{case\_cost} \times \text{case\_quantity}$$
    $$\text{unit\_cost} = \frac{\text{case\_cost}}{\text{units\_per\_case}}$$
    $$\text{invoice\_total} = \sum(\text{computed\_line\_totals}) + \text{fees} - \text{discounts}$$
  - Any discrepancy exceeding $\$0.01$ is flagged with an explicit audit warning (e.g. detecting bottle deposit surcharge exclusions or handwritten quantity strike-throughs).
  - Target retail price suggestions are computed entirely in Python Decimal based on configurable target margin percentages:
    $$\text{suggested\_price} = \mathrm{RoundTo99}\left(\frac{\text{unit\_cost}}{1 - \text{target\_margin}}\right)$$

#### Guardrail 2: Zero-LLM SQL Execution
*The LLM never generates, constructs, or executes SQL strings against the central database.*
- In **Module 5B (Ask Your Stores)**:
  - Claude functions purely as a semantic intent router. It selects from a fixed catalog of 8 pre-compiled, parameter-checked SQLAlchemy query functions:
    1. `query_sales_by_department(store_id, date_from, date_to)`
    2. `query_sales_comparison(date_from, date_to)`
    3. `query_top_items_by_sales(store_id, limit, order_by)`
    4. `query_tender_breakdown(store_id, date_from, date_to)`
    5. `query_void_counts_by_staff(store_id, min_voids)`
    6. `query_hourly_sales_pattern(store_id, business_date)`
    7. `query_reconciliation_status(store_id, date_from, date_to)`
    8. `query_business_account_usage(account_id, limit)`
  - Parameter inputs are validated via Pydantic schemas before database dispatch.
  - Queries execute through prepared statements, completely eliminating SQL injection vectors and arbitrary schema access.

---

### 3. Hardest Technical Problems Solved

#### Problem A: Detection of the Planted Cash & EOD Reconciliation Anomaly
- **The Challenge**: The retail data package contains an intentional discrepancy planted in the historical record. POS shift registers and end-of-day reports summarize expected numbers, while individual transaction tenders tell the true monetary story.
- **The Solution**: An automated reconciliation engine (`platform/reconciliation.py`) inspects all 84 audit days across BL01 and BL02. By aggregating actual transaction tenders (`Tender.amount` where `tender_type == 'CASH'`) against `ShiftSummary.cash_total` and `EODSummary.cash_total`:
  - **Identified Anomaly 1**: Store `BL02` on `2026-10-09`, Shift 2. Expected cash total from register summary was $\$1,240.00$, but actual logged cash tenders summed to $\$1,220.00$ (a **-$20.00 cash variance**).
  - **Identified Anomaly 2**: Store `BL01` on `2026-10-04`. Expected EOD gross sales were $\$10.00$ higher than the sum of itemized transactions due to an untracked terminal discrepancy.
- Both anomalies are highlighted on the dashboard with dedicated audit badges and root-cause transaction drilldowns.

#### Problem B: Bi-Directional Price Change State Machine with In-Store Rejection Recovery
- **The Challenge**: Updating retail prices requires pushing XML price change files (`CHG_*.xml`) to edge hubs, waiting for edge validation, and handling rejections without corrupting store item catalogs.
- **The Solution**: A robust finite state machine (`DRAFT -> PENDING -> ACKNOWLEDGED / REJECTED -> RESENT`):
  - Every price change file is verified against in-store business constraints: price must be within $\$0.01$–$\$999.99$, description $\le 24$ characters, item and department must exist.
  - If rejected by the edge simulator (e.g. `E402: Item price exceeds maximum limit`), the platform transitions the batch to `REJECTED`, extracts the rejection reason from `REJ_*.xml`, and allows operators to fix invalid items inline.
  - Resending automatically appends an RFC-compliant revision suffix (e.g. `CHG_BL01_...-R1.xml`), ensuring idempotency while tracking the full resolution history.

#### Problem C: Worker Crash Idempotency & Ingestion Continuity
- **The Challenge**: In a busy retail environment, edge files may arrive simultaneously while the ingestion worker process is killed, restarted, or experiencing network latency.
- **The Solution**:
  - The worker utilizes a hybrid architecture: an inotify/ReadDirectoryChangesW `watchdog` observer for instant reaction coupled with a 5-second safety poll loop.
  - Every transaction insert uses PostgreSQL `ON CONFLICT (store_id, sequence_no) DO NOTHING`.
  - Damaged files are quarantined with content-hash checks, eliminating duplicate log spam while allowing valid files in the same directory to process without delay.

---

### 4. Realistic Next Steps for Production Hardening

1. **Distributed Event Streaming**:
   - Replace filesystem polling with an event-driven architecture using AWS S3 ObjectCreated events or Apache Kafka/RabbitMQ topics emitted by store edge appliances.
2. **Edge Hardware Mutual TLS (mTLS)**:
   - Implement client certificate authentication on edge file drops to ensure zero-trust hub integrity.
3. **Enterprise Multi-Tenancy & RBAC**:
   - Incorporate OAuth2/OIDC SSO (Okta, Azure AD) with role-based access control separating store managers (read-only / shift audit) from central merchandise buyers (price push authority).
4. **On-Premises OCR Fallback**:
   - Deploy local quantized vision models (e.g. Florence-2 or PaddleOCR) on edge servers to extract supplier paper slips even during internet blackouts.
