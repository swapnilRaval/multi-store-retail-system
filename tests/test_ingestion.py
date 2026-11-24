import os
import pytest
from decimal import Decimal
from platform.worker.ingest import IngestionService, compute_file_hash
from platform.db.models import (
    ProcessedFile, QuarantinedFile, ImportLog, Transaction, TransactionLine, Tender
)

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_package", "outbox"))


def test_duplicate_file_detection(db_session, ingestion_service):
    f1 = os.path.join(DATA_DIR, "TLOG_BL02_000052.xml")
    f2 = os.path.join(DATA_DIR, "TLOG_BL02_000052-1.xml")

    # Verify both have identical content hash
    assert compute_file_hash(f1) == compute_file_hash(f2)

    # Ingest first
    log1 = ingestion_service.process_file(f1)
    assert log1 is not None
    assert log1.records_accepted > 0

    # Ingest second identical file
    log2 = ingestion_service.process_file(f2)
    assert log2 is None  # Skipped via Level 1 hash dedup

    # Verify database has only 1 processed_files record for this hash
    hash_val = compute_file_hash(f1)
    pf_count = db_session.query(ProcessedFile).filter_by(content_hash=hash_val).count()
    assert pf_count == 1


def test_overlapping_transactions(db_session, ingestion_service):
    f32 = os.path.join(DATA_DIR, "TLOG_BL01_000032.xml")
    f33 = os.path.join(DATA_DIR, "TLOG_BL01_000033.xml")

    # Ingest batch 32
    log32 = ingestion_service.process_file(f32)
    assert log32 is not None

    # Ingest batch 33 (which overlaps on seq 101023..101026)
    log33 = ingestion_service.process_file(f33)
    assert log33 is not None
    assert log33.records_duplicate == 4  # The 4 overlapping transactions detected!

    # Check that each sequence number is in database exactly once
    for seq in [101023, 101024, 101025, 101026]:
        count = db_session.query(Transaction).filter_by(store_id="BL01", sequence_no=seq).count()
        assert count == 1


def test_damaged_file_quarantine(db_session, ingestion_service):
    damaged_file = os.path.join(DATA_DIR, "TLOG_BL02_000047.xml")
    subsequent_file = os.path.join(DATA_DIR, "TLOG_BL02_000048.xml")

    # Ingest damaged file
    res = ingestion_service.process_file(damaged_file)
    assert res is None

    # Verify quarantined_files entry
    q = db_session.query(QuarantinedFile).filter_by(file_name="TLOG_BL02_000047.xml").first()
    assert q is not None
    assert q.error_stage == "PARSING"
    assert "no element found" in q.reason.lower() or "syntax" in q.reason.lower() or "unclosed" in q.reason.lower()

    # Verify pipeline continues with subsequent file without failure
    log48 = ingestion_service.process_file(subsequent_file)
    assert log48 is not None
    assert log48.records_accepted > 0


def test_unknown_references_flagged(db_session, ingestion_service):
    # BL01 batch 50 has unknown device R9
    f_dev = os.path.join(DATA_DIR, "TLOG_BL01_000050.xml")
    log_dev = ingestion_service.process_file(f_dev)
    assert log_dev is not None
    assert log_dev.records_flagged > 0

    tx_r9 = db_session.query(Transaction).filter_by(store_id="BL01", sequence_no=101568).first()
    assert tx_r9 is not None
    assert tx_r9.is_flagged_for_review is True
    assert "Unknown device R9" in tx_r9.flag_reason

    # BL02 batch 36 has unknown department 77
    f_dept = os.path.join(DATA_DIR, "TLOG_BL02_000036.xml")
    log_dept = ingestion_service.process_file(f_dept)
    assert log_dept is not None

    line_d77 = db_session.query(TransactionLine).filter_by(department_code="77").first()
    assert line_d77 is not None
    assert line_d77.is_flagged_for_review is True
    assert "Unknown department 77" in line_d77.flag_reason

    # BL01 batch 85 (JSON) has unknown account BA-0999
    f_acc = os.path.join(DATA_DIR, "TLOG_BL01_000085.json")
    log_acc = ingestion_service.process_file(f_acc)
    assert log_acc is not None

    tender_acc = db_session.query(Tender).filter_by(account_id="BA-0999").first()
    assert tender_acc is not None
    assert tender_acc.is_flagged_for_review is True
    assert "Unknown account BA-0999" in tender_acc.flag_reason


def test_kill_and_restart_catches_up_no_dupes(db_session, ingestion_service):
    """Simulates mid-run restart and verifies catch-up with zero duplicates."""
    f1 = os.path.join(DATA_DIR, "TLOG_BL01_000002.xml")
    f2 = os.path.join(DATA_DIR, "TLOG_BL01_000003.xml")

    # Ingest f1
    ingestion_service.process_file(f1)
    tx_count_before = db_session.query(Transaction).count()

    # Simulate restart: create brand new session and service
    new_service = IngestionService(db_session)

    # Re-process f1 and process f2
    res1 = new_service.process_file(f1)
    assert res1 is None  # Skipped via Level 1 hash check!

    res2 = new_service.process_file(f2)
    assert res2 is not None
    assert res2.records_accepted > 0

    # Ensure all new records (accepted + flagged) were inserted with zero duplicates
    total_new_inserted = res2.records_accepted + res2.records_flagged
    tx_count_after = db_session.query(Transaction).count()
    assert tx_count_after == tx_count_before + total_new_inserted
    assert res2.records_duplicate == 0
