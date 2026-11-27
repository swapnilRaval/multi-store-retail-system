import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from decimal import Decimal
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
if "platform" in sys.modules and not hasattr(sys.modules["platform"], "db"):
    del sys.modules["platform"]

from platform.db.session import SessionLocal
from platform.db.models import Item, Department, PriceChange, BusinessAccount, Tender, Transaction
from platform.api.services import (
    apply_price_rule,
    write_change_file_to_inbox,
    submit_price_change,
    get_price_list,
    preview_bulk_price_change,
    fix_and_resend_price_change,
    get_business_accounts,
    get_business_account_statement
)
from platform.api.schemas import PriceChangeItemInput
from platform.worker.ingest import IngestionService
from platform.api.main import app


def test_bulk_rule_engine_calculations():
    """Verify price rule engine percentage, fixed deltas, and rounding modes using exact Decimal math."""
    # 1. Percentage increase with no special rounding
    p1 = apply_price_rule(Decimal("4.45"), "PERCENTAGE", Decimal("10"), "NONE")
    assert p1 == Decimal("4.90")  # 4.45 * 1.10 = 4.895 -> 4.90

    # 2. Percentage increase rounded to nearest .99
    # 4.45 * 1.10 = 4.895 -> nearest .99 is 4.99 (distance 0.095 vs 3.99 dist 0.905)
    p2 = apply_price_rule(Decimal("4.45"), "PERCENTAGE", Decimal("10"), "NEAREST_99")
    assert p2 == Decimal("4.99")

    # 3. Small percentage increase rounding to nearest .99
    # 4.00 * 1.03 = 4.12 -> nearest .99 is 3.99 (distance 0.13 vs 4.99 dist 0.87)
    p3 = apply_price_rule(Decimal("4.00"), "PERCENTAGE", Decimal("3"), "NEAREST_99")
    assert p3 == Decimal("3.99")

    # 4. Rounded to nearest .49
    # 4.00 * 1.10 = 4.40 -> nearest .49 is 4.49 (distance 0.09 vs 3.49 dist 0.91)
    p4 = apply_price_rule(Decimal("4.00"), "PERCENTAGE", Decimal("10"), "NEAREST_49")
    assert p4 == Decimal("4.49")

    # 5. Fixed amount addition
    p5 = apply_price_rule(Decimal("3.50"), "FIXED", Decimal("0.75"), "NONE")
    assert p5 == Decimal("4.25")

    # 6. Bounds enforcement: lower bound > 0.00
    p_low = apply_price_rule(Decimal("0.50"), "FIXED", Decimal("-1.00"), "NONE")
    assert p_low == Decimal("0.01")

    # 7. Bounds enforcement: upper bound <= 999.99
    p_high = apply_price_rule(Decimal("950.00"), "FIXED", Decimal("100.00"), "NONE")
    assert p_high == Decimal("999.99")


def test_write_change_file_xml_format_and_atomic_write():
    """Verify change file is written with valid XML format per spec §7 and atomic .tmp rename."""
    with tempfile.TemporaryDirectory() as tmpdir:
        items = [
            {"action": "update", "code": "200000001025", "variant": "000", "price": Decimal("4.45")},
            {"action": "add", "code": "085612000778", "variant": "000", "description": "Ginger Beer 12oz",
             "dept": "11", "price": Decimal("2.29"), "tax_group": "T1", "min_age": 0, "unit": "EA", "containers": 1},
            {"action": "deactivate", "code": "200000002084", "variant": "000"}
        ]
        change_id = "CHG-TEST-0001"
        file_path, xml_str = write_change_file_to_inbox(change_id, "BL01", items, inbox_dir=tmpdir)

        assert os.path.exists(file_path)
        assert file_path.endswith("CHG-TEST-0001.xml")
        # Ensure no residual .tmp file
        assert not os.path.exists(os.path.join(tmpdir, "CHG-TEST-0001.tmp"))

        # Verify XML structure per Spec §7
        root = ET.fromstring(xml_str)
        assert root.tag == "ChangeFile"
        assert root.attrib["changeId"] == "CHG-TEST-0001"
        assert root.attrib["storeId"] == "BL01"
        assert "created" in root.attrib

        item_elements = root.findall("./Items/Item")
        assert len(item_elements) == 3
        assert item_elements[0].attrib["action"] == "update"
        assert item_elements[0].attrib["price"] == "4.45"
        assert item_elements[1].attrib["action"] == "add"
        assert item_elements[1].attrib["description"] == "Ginger Beer 12oz"
        assert item_elements[2].attrib["action"] == "deactivate"


def test_submit_price_change_idempotency_and_restart(db_session):
    """
    CRITICAL IDEMPOTENCY TEST:
    Verifies that a change marked PENDING or APPLIED cannot be double-submitted,
    even across platform restart (simulated by closing and re-opening DB sessions).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        change_id = "CHG-IDEMP-TEST-001"
        items = [
            PriceChangeItemInput(action="update", code="200000001025", variant="000", price=Decimal("5.25"))
        ]

        # 1. First submission succeeds and writes file
        pc1 = submit_price_change(db_session, "BL01", items, change_id=change_id, inbox_dir=tmpdir)
        assert pc1.status == "PENDING"
        assert pc1.change_id == change_id

        # 2. Simulate platform restart: close session, create brand new session
        db_session.expire_all()
        new_session = SessionLocal()
        try:
            # 3. Attempting to resubmit the exact same change_id MUST raise 409 Conflict
            with pytest.raises(HTTPException) as exc_info:
                submit_price_change(new_session, "BL01", items, change_id=change_id, inbox_dir=tmpdir)
            assert exc_info.value.status_code == 409
            assert "already in state 'PENDING'" in exc_info.value.detail

            # 4. Verify status transition to APPLIED prevents resend as well
            db_pc = new_session.query(PriceChange).filter_by(change_id=change_id).first()
            db_pc.status = "APPLIED"
            new_session.commit()

            with pytest.raises(HTTPException) as exc_info2:
                submit_price_change(new_session, "BL01", items, change_id=change_id, inbox_dir=tmpdir)
            assert exc_info2.value.status_code == 409
            assert "already in state 'APPLIED'" in exc_info2.value.detail
        finally:
            new_session.close()


def test_ack_resolution_updates_database_item_price(db_session, ingestion_service):
    """Verify that ingesting an ACK_*.xml transitions PriceChange to APPLIED and updates Item.price."""
    # Ensure item exists in DB
    item = db_session.query(Item).filter_by(item_code="200000001025", variant_code="000").first()
    if not item:
        item = Item(item_code="200000001025", variant_code="000", description="Test Item", department_code="11", price=Decimal("4.00"), active=True)
        db_session.add(item)
        db_session.commit()

    change_id = "CHG-ACK-TEST-0001"
    pc = PriceChange(
        change_id=change_id,
        store_id="BL01",
        status="PENDING",
        sent_file_path="inbox/CHG-ACK-TEST-0001.xml",
        raw_xml="<ChangeFile/>",
        payload=[{"action": "update", "code": "200000001025", "variant": "000", "price": "4.99"}],
        created_at=datetime.now(timezone.utc)
    )
    db_session.add(pc)
    db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        ack_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ChangeAck changeId="{change_id}" storeId="BL01" processed="2026-10-25 08:30:00" result="APPLIED">
  <ItemResult code="200000001025" variant="000" action="update" result="APPLIED"/>
</ChangeAck>
"""
        ack_file = os.path.join(tmpdir, f"ACK_BL01_{change_id}.xml")
        with open(ack_file, "w", encoding="utf-8") as f:
            f.write(ack_xml)

        ingestion_service.process_file(ack_file)

        # Refresh from DB
        db_session.expire_all()
        refreshed_pc = db_session.query(PriceChange).filter_by(change_id=change_id).first()
        assert refreshed_pc.status == "APPLIED"
        assert refreshed_pc.resolved_at is not None

        refreshed_item = db_session.query(Item).filter_by(item_code="200000001025", variant_code="000").first()
        assert refreshed_item.price == Decimal("4.99")


def test_rejection_resolution_and_fix_and_resend(db_session, ingestion_service):
    """
    Verify full reject -> fix -> resend lifecycle:
    1. A change is rejected with error code & reason preserved.
    2. Item price is NOT updated.
    3. Fix & Resend creates a NEW PriceChange record linked via parent_change_id.
    """
    change_id = "CHG-REJ-TEST-0001"
    pc = PriceChange(
        change_id=change_id,
        store_id="BL01",
        status="PENDING",
        sent_file_path="inbox/CHG-REJ-TEST-0001.xml",
        raw_xml="<ChangeFile/>",
        payload=[{"action": "update", "code": "200000001025", "variant": "000", "price": "1000.00"}],
        created_at=datetime.now(timezone.utc)
    )
    db_session.add(pc)
    db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        rej_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ChangeReject changeId="{change_id}" storeId="BL01" processed="2026-10-25 08:35:00" errorCode="E318" message="Price exceeds maximum allowed 999.99"/>
"""
        rej_file = os.path.join(tmpdir, f"REJ_BL01_{change_id}.xml")
        with open(rej_file, "w", encoding="utf-8") as f:
            f.write(rej_xml)

        ingestion_service.process_file(rej_file)

        db_session.expire_all()
        rej_pc = db_session.query(PriceChange).filter_by(change_id=change_id).first()
        assert rej_pc.status == "REJECTED"
        assert rej_pc.error_code == "E318"
        assert "Price exceeds maximum" in rej_pc.rejection_reason

        # Now execute Fix & Resend with corrected price
        corrected_items = [
            PriceChangeItemInput(action="update", code="200000001025", variant="000", price=Decimal("9.99"))
        ]
        resend_resp = fix_and_resend_price_change(db_session, change_id, corrected_items, inbox_dir=tmpdir)

        assert resend_resp.parent_change_id == change_id
        assert resend_resp.change_id == f"{change_id}-R1"
        assert resend_resp.status == "PENDING"

        # Verify original record remained REJECTED
        orig_check = db_session.query(PriceChange).filter_by(change_id=change_id).first()
        assert orig_check.status == "REJECTED"

        # Verify new file was written to inbox
        assert os.path.exists(os.path.join(tmpdir, f"{change_id}-R1.xml"))


def test_business_accounts_and_monthly_statement(db_session):
    """Verify business account monthly statement calculation with exact Decimal arithmetic."""
    # Ensure a test business account exists
    acct = db_session.query(BusinessAccount).filter_by(account_id="BA-TEST-01").first()
    if not acct:
        acct = BusinessAccount(
            account_id="BA-TEST-01",
            business_name="Test Engineering Corp",
            home_store="BL01",
            credit_limit=Decimal("1000.00"),
            terms="NET30",
            status="ACTIVE"
        )
        db_session.add(acct)
        db_session.commit()

    # Add prior month transaction (Opening balance)
    prior_tx = Transaction(
        store_id="BL01",
        sequence_no=9001,
        business_date=date(2026, 9, 25),
        batch_seq=1,
        type="SALE",
        status="COMPLETED",
        device_id="R1",
        staff_id="101",
        shift_no=1,
        started_at=datetime(2026, 9, 25, 10, 0, tzinfo=timezone.utc),
        ended_at=datetime(2026, 9, 25, 10, 5, tzinfo=timezone.utc),
        grand_total=Decimal("150.00")
    )
    db_session.add(prior_tx)
    db_session.flush()

    prior_tender = Tender(
        transaction_id=prior_tx.id,
        tender_type="ACCOUNT",
        amount=Decimal("150.00"),
        account_id="BA-TEST-01"
    )
    db_session.add(prior_tender)

    # Add current month transactions (October 2026)
    curr_tx = Transaction(
        store_id="BL01",
        sequence_no=9002,
        business_date=date(2026, 10, 10),
        batch_seq=1,
        type="SALE",
        status="COMPLETED",
        device_id="R1",
        staff_id="101",
        shift_no=1,
        started_at=datetime(2026, 10, 10, 11, 0, tzinfo=timezone.utc),
        ended_at=datetime(2026, 10, 10, 11, 5, tzinfo=timezone.utc),
        grand_total=Decimal("220.50")
    )
    db_session.add(curr_tx)
    db_session.flush()

    curr_tender = Tender(
        transaction_id=curr_tx.id,
        tender_type="ACCOUNT",
        amount=Decimal("220.50"),
        account_id="BA-TEST-01"
    )
    db_session.add(curr_tender)
    db_session.commit()

    # Request statement for October 2026
    stmt = get_business_account_statement(db_session, "BA-TEST-01", 2026, 10)
    assert stmt.account_id == "BA-TEST-01"
    assert stmt.opening_balance == "150.00"
    assert stmt.total_charges == "220.50"
    assert stmt.total_payments == "0.00"
    assert stmt.closing_balance == "370.50"  # 150.00 + 220.50
    assert stmt.available_credit == "629.50"  # 1000.00 - 370.50
    assert len(stmt.charges) == 1
    assert stmt.charges[0].amount == "220.50"
