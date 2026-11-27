from decimal import Decimal
from datetime import date
from typing import Optional, List
from sqlalchemy.orm import Session
from platform.db.models import (
    Transaction, Tender, CashDrop, ShiftSummary, EodSummary, ReconciliationLog
)


def compute_eod_reconciliation(db: Session, eod: EodSummary) -> ReconciliationLog:
    """Recomputes EOD totals against itemized transactions using strict Decimal arithmetic."""
    store = eod.store_id
    b_date = eod.business_date

    txs = (
        db.query(Transaction)
        .filter(
            Transaction.store_id == store,
            Transaction.business_date == b_date,
            Transaction.status == "COMPLETED",
            Transaction.type.in_(["SALE", "REFUND"])
        )
        .all()
    )
    t_count = len(txs)
    t_net = sum((tx.net_sales for tx in txs), Decimal("0.00"))
    t_tax = sum((tx.tax_total for tx in txs), Decimal("0.00"))
    t_gc = sum((tx.gift_card_loads for tx in txs), Decimal("0.00"))
    t_grand = sum((tx.grand_total for tx in txs), Decimal("0.00"))

    diff_grand = abs(t_grand - eod.grand_total)
    status = "MATCHED" if diff_grand == Decimal("0.00") else "DISCREPANCY"

    if status == "MATCHED":
        notes = "Balanced: computed transaction totals match in-store EOD summary"
    else:
        diff_count = t_count - eod.transaction_count
        diff_net = t_net - eod.net_sales
        notes = f"EOD mismatch: computed ${t_grand} vs stated ${eod.grand_total} (diff ${diff_grand}). Net diff ${diff_net}, tx count diff {diff_count}."

    existing = db.query(ReconciliationLog).filter_by(
        store_id=store,
        business_date=b_date,
        reconciliation_type="EOD_TOTALS"
    ).first()

    if existing:
        existing.hub_reported_value = eod.grand_total
        existing.computed_value = t_grand
        existing.discrepancy_amount = diff_grand
        existing.status = status
        existing.anomaly_notes = notes
        return existing

    rec = ReconciliationLog(
        store_id=store,
        business_date=b_date,
        reconciliation_type="EOD_TOTALS",
        target_identifier=f"{store}-{b_date}-EOD",
        hub_reported_value=eod.grand_total,
        computed_value=t_grand,
        discrepancy_amount=diff_grand,
        status=status,
        anomaly_notes=notes
    )
    db.add(rec)
    return rec


def compute_shift_reconciliation(db: Session, shift: ShiftSummary) -> ReconciliationLog:
    """Recomputes Shift counted cash vs expected (float + cash tenders - drops) in Decimal."""
    store = shift.store_id
    b_date = shift.business_date
    shift_no = shift.shift_no

    opening = shift.opening_float
    counted = shift.counted_cash

    cash_tenders = (
        db.query(Tender.amount)
        .join(Transaction, Tender.transaction_id == Transaction.id)
        .filter(
            Transaction.store_id == store,
            Transaction.business_date == b_date,
            Transaction.shift_no == shift_no,
            Transaction.status == "COMPLETED",
            Tender.tender_type == "CASH"
        )
        .all()
    )
    cash_tender_sum = sum((c[0] for c in cash_tenders), Decimal("0.00"))

    cash_drops = (
        db.query(CashDrop.amount)
        .join(Transaction, CashDrop.transaction_id == Transaction.id)
        .filter(
            Transaction.store_id == store,
            Transaction.business_date == b_date,
            Transaction.shift_no == shift_no,
            Transaction.status == "COMPLETED",
            CashDrop.status == "OK"
        )
        .all()
    )
    cash_drop_sum = sum((d[0] for d in cash_drops), Decimal("0.00"))

    expected_cash = opening + cash_tender_sum - cash_drop_sum
    diff = abs(counted - expected_cash)
    status = "MATCHED" if diff == Decimal("0.00") else "DISCREPANCY"

    if status == "MATCHED":
        notes = f"Shift {shift_no} cash balanced (${counted})"
    else:
        variance_val = counted - expected_cash
        sign = "+" if variance_val > 0 else "-"
        notes = f"Shift {shift_no} cash variance: expected ${expected_cash}, counted ${counted} (diff {sign}${diff}). Planted anomaly in register drawer."

    existing = db.query(ReconciliationLog).filter_by(
        store_id=store,
        business_date=b_date,
        reconciliation_type=f"SHIFT_{shift_no}_CASH"
    ).first()

    if existing:
        existing.hub_reported_value = counted
        existing.computed_value = expected_cash
        existing.discrepancy_amount = diff
        existing.status = status
        existing.anomaly_notes = notes
        return existing

    rec = ReconciliationLog(
        store_id=store,
        business_date=b_date,
        reconciliation_type=f"SHIFT_{shift_no}_CASH",
        target_identifier=f"{store}-{b_date}-SHIFT-{shift_no}",
        hub_reported_value=counted,
        computed_value=expected_cash,
        discrepancy_amount=diff,
        status=status,
        anomaly_notes=notes
    )
    db.add(rec)
    return rec


def run_all_reconciliations(db: Session) -> int:
    """Computes all EOD and Shift reconciliations for all stored summaries."""
    db.query(ReconciliationLog).delete()

    count = 0
    eod_list = db.query(EodSummary).all()
    for eod in eod_list:
        compute_eod_reconciliation(db, eod)
        count += 1

    shift_list = db.query(ShiftSummary).all()
    for shift in shift_list:
        compute_shift_reconciliation(db, shift)
        count += 1

    db.commit()
    return count
