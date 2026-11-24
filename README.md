# Brightleaf Market — Multi-Store Retail Operations Platform

A resilient, multi-store retail operations platform connecting in-store edge hubs with central cloud operations.

## Architecture

- **`platform/api/`**: FastAPI application exposing live ops endpoints, reconciliation data, and price change management.
- **`platform/worker/`**: Dedicated background ingestion daemon watching hub `outbox/` directories via filesystem events (`watchdog`) and safety periodic directory scans.
- **`platform/db/`**: SQLAlchemy models (exact decimal arithmetic via `NUMERIC`) and Alembic database migrations.
- **`shared/`**: Common Pydantic data models for the exchange format, imported cleanly by both `/platform` and `/simulator`.
- **`simulator/`**: Independent, swappable hub simulator for replay and inbox processing.
- **`frontend/`**: Vite + React + TypeScript operational dashboard.

## Ingestion Principles

1. **Non-mutating**: The platform NEVER deletes, moves, or renames files in `outbox/`. State is tracked strictly in the database.
2. **Two-Level Deduplication**:
   - Level 1 (File Level): SHA-256 hash deduplication prevents re-importing identical files (even if renamed).
   - Level 2 (Transaction Level): Natural composite key `(store_id, sequence_no)` prevents duplicating transactions across overlapping batch logs.
3. **Quarantine & Continuity**: Damaged or unparseable files are logged to `quarantined_files` and processing continues without breaking the pipeline.
4. **Crash-Safe Catch-Up**: Processing is strictly idempotent; if the worker restarts, it scans and catches up with zero duplicates.

## Setup & Running

```bash
# 1. Environment & Dependencies
python -m venv .venv
source .venv/bin/activate  # or .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Database Migrations
alembic upgrade head

# 3. Start Ingestion Worker
python -m platform.worker.main

# 4. Start API Server
uvicorn platform.api.main:app --reload --port 8000
```
