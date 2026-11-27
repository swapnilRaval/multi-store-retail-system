# Brightleaf Multi-Store Retail Operations Platform
## End-to-End Demo Video Script (5–10 Minutes)

> [!NOTE]
> An automated, high-definition (1920x1080) walkthrough video recorded directly from the running web application via Playwright is available at [docs/demo_walkthrough.webm](file:///d:/Swapnil/Interview-task-2/docs/demo_walkthrough.webm).

**Target Runtime**: 9 minutes 30 seconds  
**Speaker**: Technical Lead / Systems Architect  
**Setup Checklist Before Recording**:
1. PostgreSQL service running (`localhost:5432/brightleaf`) with full migrations applied.
2. FastAPI backend running on `http://127.0.0.1:8000`.
3. Vite frontend running on `http://localhost:5173`.
4. Edge simulator running in replay or watch mode (`python -m simulator.main watch-inbox`).
5. Open browser window full screen to `http://localhost:5173`.
6. Open terminal window split side-by-side or on second monitor showing backend/simulator logs.

---

### Beat 1: Ingestion & Edge Resilience (0:00 – 1:30)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **0:00 - 0:30** | VS Code / Terminal view showing repo structure (`platform/`, `simulator/`, `data_package/`). | Display `data_package/outbox/` containing raw XML v2 (BL01) and JSON v3 (BL02) files. Run: `python -m platform.worker.main` | "Welcome to the Brightleaf Retail Operations Platform. In multi-store retail, central operations face two fundamental challenges: heterogeneous edge environments and fragile network conditions. Here, Store BL01 runs legacy XML POS software, while Store BL02 runs modern JSON. Our central ingestion worker continuously processes both streams without mutating or moving files from the store outboxes." | Non-mutating outbox contract: edge hubs own the outbox files; platform maintains state purely via database hashes. |
| **0:30 - 1:00** | Terminal logs showing file processing. Trigger simulator damage injection: `python -m simulator.main inject-damage BL01 79` | Worker terminal displays quarantine warning for corrupted file `TLOG_BL01_000079.json`. | "To demonstrate edge fault tolerance, notice what happens when a corrupted file arrives—here, simulated line-noise corruption. The ingestion worker immediately detects the structural truncation, records full forensic metadata in our `quarantined_files` table, and continues processing downstream logs without blocking the pipeline." | Resilient error isolation: bad files are quarantined; good files continue ingesting with zero pipeline downtime. |
| **1:00 - 1:30** | Kill the worker process (`Ctrl+C`), re-emit files via simulator: `python -m simulator.main re-emit BL01 10`, then restart worker. | Ingestion logs show files scanned and deduplicated with 0 duplicate records created. | "Now, we simulate an unexpected worker crash. Files are re-emitted by the store hub. When the worker restarts, our two-level deduplication engine activates: Level 1 validates the SHA-256 content hash, and Level 2 enforces natural composite keys `(store_id, sequence_no)`. The worker catches up instantaneously with exactly zero duplicate transactions." | Two-level deduplication: Level 1 SHA-256 hash + Level 2 composite sequence key. |

---

### Beat 2: Live Operational Dashboard (1:30 – 3:00)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **1:30 - 2:00** | Browser view of `http://localhost:5173/dashboard`. Enterprise dark-mode design system. | Switch between Store BL01 (Ridgefield) and Store BL02 (Downtown) using the top navigation switcher. | "Switching to our operational dashboard, designed with a dark-mode CRM design system inspired by tools like Linear and Stripe. Notice the active store selector at top: we can toggle seamlessly between Ridgefield and Downtown, viewing aggregated daily performance across both stores or drilling into individual locations." | Information density vs clarity: high data density without clutter; consistent 4px grid and monospace financial numbers. |
| **2:00 - 2:30** | Hover over KPI cards: Gross Sales, Net Sales, Tax Collected, Refund Total, Customer Count. | Select business date `2026-10-14` on the date picker. | "All headline figures are calculated dynamically using exact Decimal arithmetic. For October 14th, we see total gross sales, exact sales tax collected across taxable categories, net revenue, and total transaction counts. Hovering over the Hourly Sales chart displays sales velocity throughout the business day." | Exact arithmetic: all totals computed via Python `Decimal` / PostgreSQL `NUMERIC` types, never floating-point. |
| **2:30 - 3:00** | Scroll down to Dynamic Tender Breakdown and Operational Watch List. | Click on a transaction row in the Watch List to open the slide-over transaction detail drawer. | "Below, our tender breakdown dynamically classifies tender methods: Cash, Credit Card, Debit, and House Business Accounts. And on the right, our Operational Watch List flags high-risk events: voids, manager overrides, and cash refunds, allowing operators to audit individual receipts with complete line-item breakdown." | Real-time audit visibility: suspicious transactions flagged immediately for loss prevention. |

---

### Beat 3: Cash & Shift Reconciliation & The Planted Anomaly (3:00 – 4:30)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **3:00 - 3:30** | Navigate to `http://localhost:5173/reconciliation`. Display the multi-day audit table. | Scroll through audit logs showing balanced days ($0.00 variance) highlighted in emerald. | "Now, let's examine cash and shift reconciliation. In retail grocery, cash drawers must balance between the register summary report and actual logged tender events. Across our two-week dataset, 77 audits balance cleanly with exactly zero dollars variance." | Automated multi-level reconciliation: register shift summary vs tender logs and EOD totals. |
| **3:30 - 4:00** | Filter/locate date `2026-10-09` for Store BL02 (Downtown). Highlight the amber variance card: `-$20.00 CASH VARIANCE`. | Click on the `2026-10-09 BL02 Shift 2` audit card to expand shift details. | "Here is the planted anomaly from Phase 4: On October 9th, Shift 2 at Store BL02 reported an expected cash total of $1,240.00 from terminal z-reports. However, our tender aggregation engine sums every cash tender transaction and uncovers exactly $1,220.00—identifying a real-world -$20.00 cash shortage." | Real anomaly detection: catches intentional discrepancies between register summaries and transaction logs. |
| **4:00 - 4:30** | Navigate to `2026-10-04` for Store BL01. Highlight the EOD Totals variance of `+$10.00`. | Show comparison table between reported EOD gross vs sum of itemized line totals. | "Similarly, on October 4th at BL01, our system isolates a $10.00 difference between EOD reported gross sales and itemized transaction lines. The platform pinpoints the exact terminal and timestamp responsible, providing clear audit trails for store management." | Complete audit transparency: automated variance computation eliminates manual spreadsheet reconciliation. |

---

### Beat 4: Price Change Pipeline & In-Store Protocol (4:30 – 6:00)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **4:30 - 5:00** | Navigate to `http://localhost:5173/price-lists`. Display active catalog (50 items). | Click 'Bulk Price Adjustment' button. Select department 'Produce', enter `+5%` markup with `Round to .99`. Click 'Preview'. | "In Phase 5, we built the bi-directional price change pipeline. Here is the active catalog. Let's adjust Produce prices up by 5% with .99 rounding. Notice our preview table instantly computes new prices and projected margins using exact Decimal arithmetic without touching the database." | Atomic price rule preview: calculations happen in memory before operator confirmation. |
| **5:00 - 5:30** | Click 'Apply & Send to Store Hub'. Switch to simulator terminal showing `watch-inbox`. | Terminal shows simulator picking up `CHG_BL01_...xml` via atomic rename and writing `ACK_BL01_...xml`. | "When confirmed, the platform formats an XML price change document adhering to the hub specification. It writes atomically to the store's `inbox/` using a `.tmp` file and rename. The simulator validates the payload, updates its edge register catalog, and emits an `ACK`. Our frontend transitions the batch state to 'Applied' in real time." | Atomic file exchange: `.tmp` write prevents partial file reads by store edge daemons. |
| **5:30 - 6:00** | Go to 'Change Pipeline' tab. Edit an item with an intentional error (price `$1,050.00` exceeding max `$999.99`). Submit. | Simulator rejects with `REJ_...xml (Error E402)`. Click 'Fix & Resend', change price to `$4.99`, resubmit. | "Watch our live reject-and-resend loop. If an operator submits an invalid price exceeding the $999.99 store limit, the edge hub rejects it with error code `E402`. The platform flags the batch as Rejected, displays the error message, and provides an inline editor. When fixed and resent, the system increments the revision suffix to `-R1` and achieves a clean `ACK`." | Fault-tolerant state machine: handles edge rejections gracefully with full revision history. |

---

### Beat 5: AI Feature 5A — Invoice Capture & Zero-LLM Math Validation (6:00 – 7:30)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **6:00 - 6:30** | Navigate to `http://localhost:5173/invoices`. Click on 'Sample Invoices' dropdown. | Select `01-cascade-beverage.pdf` (text PDF) or `03-greenline-produce.jpg` (photo). Click 'Extract & Analyze Invoice'. | "Now we enter Phase 6: AI-assisted operations. In Module 5A, store managers process supplier delivery invoices. We support text PDFs, scanned documents, and phone camera photos. Let's select this delivery slip from Greenline Produce and send it to Claude Sonnet." | Multi-modal vision extraction: processes diverse invoice formats (PDF, scan, mobile photo). |
| **6:30 - 7:00** | Extraction results load. Show side-by-side view: extracted line items, supplier matching, and validation alerts. | Point to the 'Verification & Audit' section displaying the flagged handwritten discrepancy. | "Remember our non-negotiable architectural rule: The LLM NEVER does arithmetic. Claude extracts raw text and detected visual values into strict Pydantic models. Our Python Decimal validation engine then re-computes every single calculation: case costs, unit prices, delivery fees, and line totals. Notice it immediately flags this handwritten quantity adjustment where 5 cases were crossed out and adjusted to 4." | Zero-LLM Arithmetic: 100% of arithmetic, totals, and validations are computed by Python Decimal code. |
| **7:00 - 7:30** | Scroll down to the Pricing & Margins table. | Show item code fuzzy matching to store catalog, cost increase alert, and suggested retail price with 35% target margin. Click 'Confirm & Push to Price Pipeline'. | "Furthermore, our supplier item code matcher matches descriptions to existing POS SKUs. When a supplier cost increase compresses store gross margin, the engine automatically recommends a new retail price to preserve margin, which can be sent directly into our Phase 5 price pipeline." | Closed-loop retail ops: supplier invoice capture directly triggers retail price recommendations. |

---

### Beat 6: AI Feature 5B — Ask Your Stores Natural Language & Tool Calling (7:30 – 8:45)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **7:30 - 8:00** | Navigate to `http://localhost:5173/ask-stores`. Display conversational AI interface. | Type query: *"Compare produce department sales between Ridgefield and Downtown for the last two weeks."* Click Send. | "In Module 5B—'Ask Your Stores'—operational managers can ask natural language questions across both stores. Here is our second non-negotiable principle: The LLM NEVER writes or executes raw SQL. It is strictly constrained to selecting and parameterizing from a catalog of 8 pre-compiled, verified query functions." | Zero-LLM SQL: Claude acts solely as an intent classifier and parameter router; zero arbitrary SQL execution. |
| **8:00 - 8:45** | Response renders: visible Tool Call badge (`query_sales_comparison`), formatted data table, and executive summary. | Type query: *"Which cashier had the highest number of item voids?"* | "Notice the transparency: our UI visibly shows the selected tool—`query_sales_comparison`—with exact validated arguments, followed by the database result table and natural language synthesis. Asking an operational question about cashier void counts routes to `query_void_counts_by_staff`, returning exact void counts per employee." | Full auditability: operators see the exact underlying function call and data table powering the AI response. |

---

### Beat 7: Architecture, Zero-LLM Guardrails & Wrap-up (8:45 – 9:30)

| Timecode | Screen Visual | Action / Command | Spoken Narration | Key Technical Point |
|---|---|---|---|---|
| **8:45 - 9:30** | Switch to terminal. Run: `.\.venv\Scripts\pytest -v` (showing 40/40 tests passing). Display `docker-compose.yml`. | Run tests, show clean test suite and container configuration. Close with browser view of dashboard. | "To wrap up: Brightleaf is backed by a consolidated test suite of 40 automated tests covering parsers, crash idempotency, reconciliation, and AI validation. It starts with a single `docker-compose up` command, respects strict financial decimal precision, and enforces zero-LLM math and zero-LLM SQL at every layer. Thank you." | Production-ready, fully tested, single-command Docker deployment with zero financial hallucinations. |
