import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from fastapi.testclient import TestClient

from platform.api.main import app
from platform.db.session import SessionLocal
from platform.db.models import (
    Store, Device, Staff, Department, Item,
    Transaction, TransactionLine, TransactionTax, Tender
)

client = TestClient(app)


@pytest.fixture
def sample_known_day(db_session):
    """
    Creates a tightly controlled set of transactions on a specific test date
    with hand-computed expected values to rigorously test:
    - Gift cards are excluded from sales
    - Voided lines are excluded from sales
    - Cancelled transactions are excluded from sales
    - Refunds properly reduce net sales
    - Counter vs. Self-Checkout separation
    - Dynamic tender discovery
    - Flagged records reporting
    """
    test_date = date(2026, 12, 1)
    store_id = "BL01"

    # Clean existing for this test date if any
    db_session.query(Transaction).filter_by(store_id=store_id, business_date=test_date).delete()
    db_session.commit()

    # Tx 1: Counter completed sale ($20.00 net sales + $1.80 tax)
    # Register R1 is COUNTER
    t1 = Transaction(
        store_id=store_id,
        sequence_no=900001,
        business_date=test_date,
        batch_seq=1,
        type="SALE",
        status="COMPLETED",
        device_id="R1",
        staff_id="201",
        shift_no=1,
        started_at=datetime(2026, 12, 1, 8, 30, tzinfo=timezone.utc),
        ended_at=datetime(2026, 12, 1, 8, 31, tzinfo=timezone.utc),
        net_sales=Decimal("20.00"),
        tax_total=Decimal("1.80"),
        gift_card_loads=Decimal("0.00"),
        grand_total=Decimal("21.80"),
        is_flagged_for_review=False
    )
    t1.lines.append(
        TransactionLine(
            line_no=1,
            line_type="ITEM",
            item_code="ITEM01",
            department_code="10",
            quantity=Decimal("2.000"),
            unit_price=Decimal("10.00"),
            extended_amount=Decimal("20.00"),
            tax_group="T1",
            is_voided=False
        )
    )
    # Voided line on t1 (should not add to sales)
    t1.lines.append(
        TransactionLine(
            line_no=2,
            line_type="ITEM",
            item_code="ITEM02",
            department_code="10",
            quantity=Decimal("1.000"),
            unit_price=Decimal("5.00"),
            extended_amount=Decimal("5.00"),
            tax_group="T1",
            is_voided=True
        )
    )
    t1.tenders.append(Tender(tender_type="CASH", amount=Decimal("21.80"), tendered=Decimal("30.00"), change=Decimal("8.20")))

    # Tx 2: Self-checkout completed sale ($30.00 net sales, $0 tax) + Gift card load ($50.00)
    # Device K1 is SELF_CHECKOUT
    t2 = Transaction(
        store_id=store_id,
        sequence_no=900002,
        business_date=test_date,
        batch_seq=1,
        type="SALE",
        status="COMPLETED",
        device_id="K1",
        staff_id="0",
        shift_no=1,
        started_at=datetime(2026, 12, 1, 9, 15, tzinfo=timezone.utc),
        ended_at=datetime(2026, 12, 1, 9, 17, tzinfo=timezone.utc),
        net_sales=Decimal("30.00"),
        tax_total=Decimal("0.00"),
        gift_card_loads=Decimal("50.00"),  # Money received, NOT a sale!
        grand_total=Decimal("80.00"),
        is_flagged_for_review=True,
        flag_reason="Self-checkout high value gift load"
    )
    t2.lines.append(
        TransactionLine(
            line_no=1,
            line_type="ITEM",
            item_code="ITEM03",
            department_code="11",
            quantity=Decimal("3.000"),
            unit_price=Decimal("10.00"),
            extended_amount=Decimal("30.00"),
            tax_group="T0",
            is_voided=False
        )
    )
    t2.lines.append(
        TransactionLine(
            line_no=2,
            line_type="GIFTCARD",
            quantity=Decimal("1.000"),
            unit_price=Decimal("50.00"),
            extended_amount=Decimal("50.00"),
            gift_card_action="LOAD",
            is_voided=False
        )
    )
    t2.tenders.append(Tender(tender_type="CARD", amount=Decimal("80.00"), card_type="VISA", card_last4="1234"))

    # Tx 3: Counter refund (-$5.00 net sales)
    t3 = Transaction(
        store_id=store_id,
        sequence_no=900003,
        business_date=test_date,
        batch_seq=1,
        type="REFUND",
        status="COMPLETED",
        device_id="R1",
        staff_id="201",
        shift_no=1,
        started_at=datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
        ended_at=datetime(2026, 12, 1, 10, 2, tzinfo=timezone.utc),
        net_sales=Decimal("-5.00"),
        tax_total=Decimal("-0.45"),
        gift_card_loads=Decimal("0.00"),
        grand_total=Decimal("-5.45"),
        is_flagged_for_review=False
    )
    t3.lines.append(
        TransactionLine(
            line_no=1,
            line_type="ITEM",
            item_code="ITEM01",
            department_code="10",
            quantity=Decimal("-1.000"),
            unit_price=Decimal("5.00"),
            extended_amount=Decimal("-5.00"),
            tax_group="T1",
            is_voided=False
        )
    )
    t3.tenders.append(Tender(tender_type="CASH", amount=Decimal("-5.45")))

    # Tx 4: Cancelled transaction ($100.00 item line, abandoned before tender)
    t4 = Transaction(
        store_id=store_id,
        sequence_no=900004,
        business_date=test_date,
        batch_seq=1,
        type="SALE",
        status="CANCELLED",
        device_id="R1",
        staff_id="201",
        shift_no=1,
        started_at=datetime(2026, 12, 1, 11, 0, tzinfo=timezone.utc),
        ended_at=datetime(2026, 12, 1, 11, 1, tzinfo=timezone.utc),
        net_sales=Decimal("0.00"),
        tax_total=Decimal("0.00"),
        gift_card_loads=Decimal("0.00"),
        grand_total=Decimal("0.00"),
        is_flagged_for_review=False
    )
    t4.lines.append(
        TransactionLine(
            line_no=1,
            line_type="ITEM",
            item_code="ITEM01",
            department_code="10",
            quantity=Decimal("10.000"),
            unit_price=Decimal("10.00"),
            extended_amount=Decimal("100.00"),
            tax_group="T1",
            is_voided=False
        )
    )

    db_session.add_all([t1, t2, t3, t4])
    db_session.commit()

    yield {
        "store_id": store_id,
        "date": test_date,
        # Expected Hand-Computed Calculations:
        # Total Sales = Tx1 ($20.00) + Tx2 ($30.00) + Tx3 (-$5.00) = $45.00
        # (Gift card $50.00 and Cancelled $100.00 are strictly EXCLUDED)
        "expected_total_sales": Decimal("45.00"),
        # Counter Sales = Tx1 ($20.00) + Tx3 (-$5.00) = $15.00
        "expected_counter_sales": Decimal("15.00"),
        # Self-checkout Sales = Tx2 ($30.00)
        "expected_self_checkout_sales": Decimal("30.00"),
        # Transaction Count = 2 completed sales (Tx1, Tx2; Tx3 is refund, Tx4 is cancelled)
        "expected_tx_count": 2,
        # Average Basket = 45.00 / 2 = $22.50
        "expected_avg_basket": Decimal("22.50"),
        # Gift Card Loads = $50.00 (from Tx2)
        "expected_gift_card_loads": Decimal("50.00"),
        # Flagged count = 1 (Tx2)
        "expected_flagged_count": 1
    }

    # Clean up
    db_session.query(Transaction).filter_by(store_id=store_id, business_date=test_date).delete()
    db_session.commit()


def test_headline_figures_logic(sample_known_day):
    exp = sample_known_day
    res = client.get(f"/api/dashboard/headline?store_id={exp['store_id']}&business_date={exp['date'].isoformat()}")
    assert res.status_code == 200
    data = res.json()

    assert data["total_sales"] == f"{exp['expected_total_sales']:.2f}"
    assert data["counter_sales"] == f"{exp['expected_counter_sales']:.2f}"
    assert data["self_checkout_sales"] == f"{exp['expected_self_checkout_sales']:.2f}"
    assert data["transaction_count"] == exp["expected_tx_count"]
    assert data["average_basket"] == f"{exp['expected_avg_basket']:.2f}"
    assert data["gift_card_loads"] == f"{exp['expected_gift_card_loads']:.2f}"
    assert data["flagged_count"] == exp["expected_flagged_count"]


def test_tenders_breakdown_dynamic(sample_known_day):
    exp = sample_known_day
    res = client.get(f"/api/dashboard/tenders?store_id={exp['store_id']}&business_date={exp['date'].isoformat()}")
    assert res.status_code == 200
    items = res.json()

    # Should have dynamic types: CASH (21.80 - 5.45 = 16.35) and CARD (80.00)
    t_map = {item["tender_type"]: item for item in items}
    assert "CASH" in t_map
    assert "CARD" in t_map
    assert t_map["CARD"]["total_amount"] == "80.00"
    assert t_map["CASH"]["total_amount"] == "16.35"


def test_departments_breakdown(sample_known_day):
    exp = sample_known_day
    res = client.get(f"/api/dashboard/departments?store_id={exp['store_id']}&business_date={exp['date'].isoformat()}")
    assert res.status_code == 200
    items = res.json()

    # Dept 10: Tx1 ($20) + Tx3 (-$5) = $15.00
    # Dept 11: Tx2 ($30) = $30.00
    dept_map = {item["department_code"]: item for item in items}
    assert "10" in dept_map
    assert "11" in dept_map
    assert dept_map["10"]["sales"] == "15.00"
    assert dept_map["11"]["sales"] == "30.00"


def test_watch_list_catches_all_exceptions(sample_known_day):
    exp = sample_known_day
    res = client.get(f"/api/dashboard/watch-list?store_id={exp['store_id']}&business_date={exp['date'].isoformat()}")
    assert res.status_code == 200
    data = res.json()

    # In our fixture:
    # Tx1 had a VOIDED line
    # Tx2 was FLAGGED
    # Tx3 was a REFUND
    # Tx4 was CANCELLED
    # All 4 transactions should be in the watch list!
    assert data["total"] == 4
    seqs = {item["sequence_no"] for item in data["items"]}
    assert seqs == {900001, 900002, 900003, 900004}


def test_transaction_search_and_detail(sample_known_day):
    exp = sample_known_day
    # Search by event_type=REFUND
    res = client.get(f"/api/transactions?store_id={exp['store_id']}&event_type=REFUND")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    refund_tx = data["items"][0]
    assert refund_tx["type"] == "REFUND"

    # Detail view
    detail_res = client.get(f"/api/transactions/{refund_tx['id']}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["sequence_no"] == 900003
    assert len(detail["lines"]) == 1
    assert detail["lines"][0]["extended_amount"] == "-5.00"
