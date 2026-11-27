# Brightleaf In-Store Hub Simulator (Module 6)

## Overview
The Hub Simulator is a standalone, decoupled component simulating the file exchange interface of the in-store edge hub. It operates entirely independently of the platform backend, API, or database infrastructure.

## Key Features & Constraints
1. **Decoupled Architecture**: Zero imports from `/platform` or platform database. It persists its own replay cursor and inbox processing history using local SQLite (`simulator_state.db`).
2. **True Hub Directory Semantics**:
   - Writes batch files (`TLOG_*`, `SHIFT_*`, `EOD_*`, `PRICELIST_*`, `ACK_*`, `REJ_*`) to `outbox/`.
   - Reads incoming change files from `inbox/`, validates them, generates `ACK_*.xml` or `REJ_*.xml` in `outbox/`, and moves processed change files to `inbox/processed/`.
   - Ignores `.tmp` half-written files.
3. **Resilient Replay**: Resumes replay from where it left off upon restart using its local SQLite cursor.
4. **Append-Only Activity Log**: Records every file emitted and inbox file processed with UTC timestamps in `simulator.log`.

## Usage & Commands

### 1. Replay Source Files
```bash
# Instantaneous replay
python -m simulator.main replay --speed 0

# Timed replay (e.g. 5 files per second)
python -m simulator.main replay --speed 5.0

# Emit up to N files
python -m simulator.main replay --speed 0 --max-files 10
```

### 2. Re-Emit Previously Emitted File (Duplicate Ingestion Testing)
```bash
python -m simulator.main re-emit TLOG_BL02_000052.xml
```

### 3. Inject Damaged / Corrupt File (Quarantine Testing)
```bash
# Inject truncated XML
python -m simulator.main inject-damage --filename TLOG_BL01_CORRUPT.xml --type TRUNCATED_XML

# Inject malformed JSON
python -m simulator.main inject-damage --filename TLOG_BL02_CORRUPT.json --type MALFORMED_JSON
```

### 4. Watch and Process `inbox/` Change Files
```bash
# Continuously watch inbox/ and generate ACK/REJ in outbox/
python -m simulator.main watch-inbox --interval 1.0

# Process pending inbox files once
python -m simulator.main scan-inbox
```

### 5. Check Simulator Status
```bash
python -m simulator.main status
```
