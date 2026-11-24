import os
from decimal import Decimal
from datetime import date
from platform.worker.parsers import parse_v2_xml, parse_v3_json
from shared.models import TransactionType, TransactionStatus, LineType, TenderType

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_package", "outbox"))


def test_v2_xml_parser():
    file_path = os.path.join(DATA_DIR, "TLOG_BL01_000001.xml")
    with open(file_path, "r", encoding="utf-8") as f:
        log = parse_v2_xml(f.read())

    assert log.format_version == "2.1"
    assert log.store_id == "BL01"
    assert log.business_date == date(2026, 10, 1)
    assert log.batch_seq == 1
    assert len(log.transactions) == 40

    # Verify first transaction
    tx1 = log.transactions[0]
    assert tx1.sequence_no == 100001
    assert tx1.type == TransactionType.SALE
    assert tx1.status == TransactionStatus.COMPLETED
    assert tx1.device_id == "R1"
    assert tx1.staff_id == "201"
    assert tx1.shift_no == 1
    assert tx1.net_sales == Decimal("3.75")
    assert tx1.tax_total == Decimal("0.36")
    assert tx1.grand_total == Decimal("4.11")

    # Lines
    assert len(tx1.lines) == 1
    assert tx1.lines[0].item_code == "200000001513"
    assert tx1.lines[0].quantity == Decimal("1")
    assert tx1.lines[0].unit_price == Decimal("3.75")
    assert tx1.lines[0].extended_amount == Decimal("3.75")

    # Tender
    assert len(tx1.tenders) == 1
    assert tx1.tenders[0].tender_type == TenderType.CASH
    assert tx1.tenders[0].amount == Decimal("4.11")
    assert tx1.tenders[0].tendered == Decimal("5.00")
    assert tx1.tenders[0].change == Decimal("0.89")


def test_v3_json_parser():
    file_path = os.path.join(DATA_DIR, "TLOG_BL02_000071.json")
    with open(file_path, "r", encoding="utf-8") as f:
        log = parse_v3_json(f.read())

    assert log.format_version == "3.0"
    assert log.store_id == "BL02"
    assert log.business_date == date(2026, 10, 11)
    assert log.batch_seq == 71
    assert len(log.transactions) == 25

    # Verify first transaction
    tx1 = log.transactions[0]
    assert tx1.sequence_no == 501461
    assert tx1.type == TransactionType.SALE
    assert tx1.status == TransactionStatus.COMPLETED
    assert tx1.device_id == "R1"
    assert tx1.staff_id == "301"
    assert tx1.shift_no == 1
    assert tx1.net_sales == Decimal("14.60")
    assert tx1.tax_total == Decimal("1.39")
    assert tx1.grand_total == Decimal("15.99")

    # Lines & minor unit conversion
    assert len(tx1.lines) == 3
    assert tx1.lines[0].item_code == "200000001117"
    assert tx1.lines[0].department_code == "11"  # Normalized from '011'
    assert tx1.lines[0].unit_price == Decimal("4.35")
    assert tx1.lines[0].extended_amount == Decimal("4.35")

    # Payments / Tender
    assert len(tx1.tenders) == 1
    assert tx1.tenders[0].tender_type == TenderType.MOBILE
    assert tx1.tenders[0].amount == Decimal("15.99")
    assert tx1.tenders[0].wallet_type == "GOOGLE_PAY"


def test_v3_refund_and_cash_drop():
    # Batch 66 for BL01 has both refund and cash drop
    file_path = os.path.join(DATA_DIR, "TLOG_BL01_000066.json")
    with open(file_path, "r", encoding="utf-8") as f:
        log = parse_v3_json(f.read())

    refunds = [tx for tx in log.transactions if tx.type == TransactionType.REFUND]
    assert len(refunds) > 0
    ref = refunds[0]
    assert ref.original_sequence_no == 101993
    assert ref.grand_total == Decimal("-4.11")

    drops = [tx for tx in log.transactions if tx.type == TransactionType.CASH_DROP]
    assert len(drops) > 0
    drop = drops[0]
    assert drop.cash_drop is not None
    assert drop.cash_drop.envelope_no == "1"
    assert drop.cash_drop.amount == Decimal("150.00")
    assert drop.cash_drop.status == "OK"
