import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from platform.db.session import SessionLocal
from platform.db.models import Transaction, TransactionLine, Tender, ReconciliationLog, BusinessAccount
from platform.ai import store_queries
from platform.ai.ask_stores import AskStoresAgent


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        # Create controlled test transactions for Ask Stores testing
        t1 = Transaction(
            store_id="BL01",
            sequence_no=880001,
            business_date=date(2026, 10, 5),
            batch_seq=1,
            type="SALE",
            status="COMPLETED",
            device_id="R1",
            staff_id="201",
            shift_no=1,
            started_at=datetime(2026, 10, 5, 10, 0, tzinfo=timezone.utc),
            ended_at=datetime(2026, 10, 5, 10, 2, tzinfo=timezone.utc),
            net_sales=Decimal("50.00"),
            tax_total=Decimal("4.50"),
            grand_total=Decimal("54.50"),
        )
        t2 = Transaction(
            store_id="BL01",
            sequence_no=880002,
            business_date=date(2026, 10, 10),
            batch_seq=1,
            type="SALE",
            status="COMPLETED",
            device_id="R1",
            staff_id="202",
            shift_no=1,
            started_at=datetime(2026, 10, 10, 12, 30, tzinfo=timezone.utc),
            ended_at=datetime(2026, 10, 10, 12, 32, tzinfo=timezone.utc),
            net_sales=Decimal("80.00"),
            tax_total=Decimal("7.20"),
            grand_total=Decimal("87.20"),
        )
        t3_cancel = Transaction(
            store_id="BL01",
            sequence_no=880003,
            business_date=date(2026, 10, 10),
            batch_seq=1,
            type="SALE",
            status="CANCELLED",
            device_id="R1",
            staff_id="201",
            shift_no=1,
            started_at=datetime(2026, 10, 10, 14, 0, tzinfo=timezone.utc),
            ended_at=datetime(2026, 10, 10, 14, 1, tzinfo=timezone.utc),
            net_sales=Decimal("30.00"),
            tax_total=Decimal("2.70"),
            grand_total=Decimal("32.70"),
        )
        session.add_all([t1, t2, t3_cancel])
        session.flush()

        l1 = TransactionLine(
            transaction_id=t1.id,
            line_no=1,
            item_code="049000000443",
            description="Cola 20oz",
            department_code="11",
            quantity=Decimal("10.000"),
            unit_price=Decimal("2.50"),
            extended_amount=Decimal("25.00"),
            is_voided=False
        )
        l2 = TransactionLine(
            transaction_id=t1.id,
            line_no=2,
            item_code="028400000116",
            description="Chips Sea Salt 2oz",
            department_code="20",
            quantity=Decimal("10.000"),
            unit_price=Decimal("2.50"),
            extended_amount=Decimal("25.00"),
            is_voided=False
        )
        l3 = TransactionLine(
            transaction_id=t2.id,
            line_no=1,
            item_code="049000000443",
            description="Cola 20oz",
            department_code="11",
            quantity=Decimal("20.000"),
            unit_price=Decimal("2.50"),
            extended_amount=Decimal("50.00"),
            is_voided=False
        )
        l4 = TransactionLine(
            transaction_id=t2.id,
            line_no=2,
            item_code="200000002015",
            description="Butter Croissant",
            department_code="14",
            quantity=Decimal("10.000"),
            unit_price=Decimal("3.00"),
            extended_amount=Decimal("30.00"),
            is_voided=False
        )
        session.add_all([l1, l2, l3, l4])

        tender1 = Tender(
            transaction_id=t1.id,
            tender_type="CARD",
            amount=Decimal("54.50")
        )
        tender2 = Tender(
            transaction_id=t2.id,
            tender_type="ACCOUNT",
            account_id="BA-0001",
            amount=Decimal("87.20")
        )
        session.add_all([tender1, tender2])

        recon = ReconciliationLog(
            store_id="BL01",
            business_date=date(2026, 10, 10),
            reconciliation_type="EOD_TOTALS",
            hub_reported_value=Decimal("87.20"),
            computed_value=Decimal("87.20"),
            discrepancy_amount=Decimal("0.00"),
            status="MATCHED",
            anomaly_notes="Balanced perfectly"
        )
        session.add(recon)

        session.commit()
        yield session
    finally:
        session.close()


def test_sales_by_department(db):
    res = store_queries.sales_by_department(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14),
        store_id="BL01"
    )
    assert res["tool"] == "sales_by_department"
    assert len(res["rows"]) > 0
    assert Decimal(res["total_store_sales"]) >= Decimal("130.00")
    depts = [r["department_code"] for r in res["rows"]]
    assert "11" in depts  # Beverages


def test_sales_comparison(db):
    res = store_queries.sales_comparison(
        db,
        period_a_start=date(2026, 10, 1),
        period_a_end=date(2026, 10, 7),
        period_b_start=date(2026, 10, 8),
        period_b_end=date(2026, 10, 14),
        store_id="BL01"
    )
    assert res["tool"] == "sales_comparison"
    assert len(res["rows"]) == 3
    sales_metric = res["rows"][0]
    assert sales_metric["metric"] == "Total Net Sales ($)"
    assert Decimal(sales_metric["period_a"]) >= Decimal("50.00")
    assert Decimal(sales_metric["period_b"]) >= Decimal("80.00")
    assert "%" in sales_metric["delta_pct"]


def test_top_items_by_sales(db):
    res = store_queries.top_items_by_sales(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14),
        store_id="BL01",
        limit=5,
        order_by="revenue"
    )
    assert res["tool"] == "top_items_by_sales"
    assert len(res["rows"]) > 0
    assert res["rows"][0]["item_code"] == "049000000443"  # Cola
    assert Decimal(res["rows"][0]["total_revenue"]) >= Decimal("75.00")


def test_tender_breakdown(db):
    res = store_queries.tender_breakdown(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14),
        store_id="BL01"
    )
    assert res["tool"] == "tender_breakdown"
    assert len(res["rows"]) >= 2
    assert Decimal(res["total_collected"]) >= Decimal("141.70")
    tenders = [r["tender_type"] for r in res["rows"]]
    assert "CARD" in tenders
    assert "ACCOUNT" in tenders


def test_void_counts_by_staff(db):
    res = store_queries.void_counts_by_staff(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14),
        store_id="BL01"
    )
    assert res["tool"] == "void_counts_by_staff"
    assert len(res["rows"]) > 0
    cancelled_staff = next(r for r in res["rows"] if r["staff_id"] == "201")
    assert cancelled_staff["cancelled_transactions"] == 1
    assert Decimal(cancelled_staff["total_void_value"]) == Decimal("32.70")


def test_hourly_sales_pattern(db):
    res = store_queries.hourly_sales_pattern(
        db,
        date_val=date(2026, 10, 10),
        store_id="BL01"
    )
    assert res["tool"] == "hourly_sales_pattern"
    assert len(res["rows"]) > 0
    active_hours = [r for r in res["rows"] if r["transactions"] > 0]
    assert len(active_hours) >= 1
    assert Decimal(active_hours[0]["net_revenue"]) == Decimal("87.20")


def test_reconciliation_status_summary(db):
    res = store_queries.reconciliation_status_summary(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14),
        store_id="BL01"
    )
    assert res["tool"] == "reconciliation_status_summary"
    assert len(res["rows"]) >= 1
    assert any(r["status"] == "MATCHED" for r in res["rows"])


def test_business_account_usage(db):
    res = store_queries.business_account_usage(
        db,
        start_date=date(2026, 10, 1),
        end_date=date(2026, 10, 14)
    )
    assert res["tool"] == "business_account_usage"
    assert len(res["rows"]) > 0
    acct1 = next(r for r in res["rows"] if r["account_id"] == "BA-0001")
    assert acct1["period_charges_count"] == 1
    assert Decimal(acct1["period_charges_total"]) == Decimal("87.20")
    assert Decimal(acct1["current_balance"]) == Decimal("87.20")


def test_ask_stores_agent_natural_language_queries(db):
    agent = AskStoresAgent(db)

    # Query 1: Top items
    resp1 = agent.answer_question("What are the top selling items in BL01?")
    assert resp1.is_unanswerable is False
    assert resp1.tool_called == "top_items_by_sales"
    assert len(resp1.result_table) > 0
    assert "Cola 20oz" in resp1.answer

    # Query 2: Staff voids
    resp2 = agent.answer_question("Who had the most cashier voids?")
    assert resp2.is_unanswerable is False
    assert resp2.tool_called == "void_counts_by_staff"
    assert len(resp2.result_table) > 0
    assert "201" in resp2.answer

    # Query 3: Deliberately unanswerable query
    resp3 = agent.answer_question("What will the weather be in Lakeport next Tuesday?")
    assert resp3.is_unanswerable is True
    assert "cannot answer that" in resp3.answer.lower()
    assert resp3.tool_called is None
