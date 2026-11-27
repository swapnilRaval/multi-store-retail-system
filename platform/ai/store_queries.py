from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Any, Optional, Literal
from sqlalchemy import func, and_, or_, desc, asc
from sqlalchemy.orm import Session

from platform.db.models import (
    Transaction,
    TransactionLine,
    Tender,
    Item,
    EodSummary,
    ShiftSummary,
    ReconciliationLog,
    BusinessAccount,
)


def _dec(val: Any) -> Decimal:
    """Format decimal to 2 decimal places."""
    if val is None:
        return Decimal("0.00")
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


DEPARTMENT_NAMES = {
    "10": "Packaged Snacks",
    "11": "Beverages",
    "12": "Fresh Produce",
    "13": "Dairy & Refrigerated",
    "14": "Bakery",
    "15": "Meat & Seafood",
    "20": "Household & Cleaning",
    "21": "Pantry & Dry Goods",
    "22": "Chilled Foods",
    "23": "Bulk Produce",
    "30": "Beer & Wine",
    "40": "General Merchandise",
    "41": "Health & Beauty",
    "50": "Paper & Packaging",
    "51": "Bottle Deposit",
    "99": "Other",
}


# --- 1. sales_by_department ---
def sales_by_department(
    db: Session,
    start_date: date,
    end_date: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Aggregates sales revenue and units sold by department for a date range."""
    query = (
        db.query(
            TransactionLine.department_code,
            func.sum(TransactionLine.extended_amount).label("net_sales"),
            func.sum(TransactionLine.quantity).label("units_sold"),
            func.count(TransactionLine.id).label("line_count"),
        )
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .filter(
            Transaction.business_date >= start_date,
            Transaction.business_date <= end_date,
            Transaction.status != "CANCELLED",
            TransactionLine.is_voided.is_(False),
        )
    )
    if store_id:
        query = query.filter(Transaction.store_id == store_id)

    query = query.group_by(TransactionLine.department_code).order_by(desc("net_sales"))
    rows = query.all()

    total_sales = sum((_dec(r.net_sales) for r in rows), Decimal("0.00"))

    result_rows = []
    for r in rows:
        dept_code = r.department_code or "99"
        dept_sales = _dec(r.net_sales)
        pct = ((dept_sales / total_sales) * 100).quantize(Decimal("0.1")) if total_sales > 0 else Decimal("0.0")
        result_rows.append({
            "department_code": dept_code,
            "department_name": DEPARTMENT_NAMES.get(dept_code, f"Dept {dept_code}"),
            "net_sales": str(dept_sales),
            "units_sold": int(r.units_sold or 0),
            "share_pct": f"{pct}%",
        })

    return {
        "tool": "sales_by_department",
        "store_id": store_id or "All Stores",
        "date_range": f"{start_date} to {end_date}",
        "total_store_sales": str(total_sales),
        "columns": ["department_code", "department_name", "net_sales", "units_sold", "share_pct"],
        "rows": result_rows,
    }


# --- 2. sales_comparison ---
def sales_comparison(
    db: Session,
    period_a_start: date,
    period_a_end: date,
    period_b_start: date,
    period_b_end: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Compares net sales, transactions count, and basket size between two periods."""
    def _get_metrics(p_start: date, p_end: date):
        q = db.query(
            func.count(Transaction.id).label("txn_count"),
            func.sum(Transaction.net_sales).label("total_sales"),
        ).filter(
            Transaction.business_date >= p_start,
            Transaction.business_date <= p_end,
            Transaction.status != "CANCELLED",
        )
        if store_id:
            q = q.filter(Transaction.store_id == store_id)
        res = q.one()
        txns = int(res.txn_count or 0)
        sales = _dec(res.total_sales)
        avg_basket = (sales / Decimal(txns)).quantize(Decimal("0.01")) if txns > 0 else Decimal("0.00")
        return txns, sales, avg_basket

    txns_a, sales_a, basket_a = _get_metrics(period_a_start, period_a_end)
    txns_b, sales_b, basket_b = _get_metrics(period_b_start, period_b_end)

    sales_delta_pct = (
        (((sales_b - sales_a) / sales_a) * 100).quantize(Decimal("0.1"))
        if sales_a > 0 else Decimal("0.0")
    )
    txn_delta_pct = (
        (((Decimal(txns_b) - Decimal(txns_a)) / Decimal(txns_a)) * 100).quantize(Decimal("0.1"))
        if txns_a > 0 else Decimal("0.0")
    )

    rows = [
        {
            "metric": "Total Net Sales ($)",
            "period_a": str(sales_a),
            "period_b": str(sales_b),
            "delta_pct": f"{'+' if sales_delta_pct >= 0 else ''}{sales_delta_pct}%",
        },
        {
            "metric": "Transaction Count",
            "period_a": str(txns_a),
            "period_b": str(txns_b),
            "delta_pct": f"{'+' if txn_delta_pct >= 0 else ''}{txn_delta_pct}%",
        },
        {
            "metric": "Average Basket Size ($)",
            "period_a": str(basket_a),
            "period_b": str(basket_b),
            "delta_pct": f"{'+' if basket_b >= basket_a else ''}{((basket_b - basket_a) / basket_a * 100).quantize(Decimal('0.1')) if basket_a > 0 else 0.0}%",
        },
    ]

    return {
        "tool": "sales_comparison",
        "store_id": store_id or "All Stores",
        "period_a": f"{period_a_start} to {period_a_end}",
        "period_b": f"{period_b_start} to {period_b_end}",
        "columns": ["metric", "period_a", "period_b", "delta_pct"],
        "rows": rows,
    }


# --- 3. top_items_by_sales ---
def top_items_by_sales(
    db: Session,
    start_date: date,
    end_date: date,
    store_id: Optional[str] = None,
    limit: int = 10,
    order_by: Literal["revenue", "quantity"] = "revenue"
) -> Dict[str, Any]:
    """Ranks top items sold by revenue or unit volume."""
    sort_col = "total_revenue" if order_by == "revenue" else "total_qty"
    query = (
        db.query(
            TransactionLine.item_code,
            TransactionLine.description,
            TransactionLine.department_code,
            func.sum(TransactionLine.quantity).label("total_qty"),
            func.sum(TransactionLine.extended_amount).label("total_revenue"),
        )
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .filter(
            Transaction.business_date >= start_date,
            Transaction.business_date <= end_date,
            Transaction.status != "CANCELLED",
            TransactionLine.is_voided.is_(False),
            TransactionLine.line_type == "ITEM",
        )
    )
    if store_id:
        query = query.filter(Transaction.store_id == store_id)

    query = query.group_by(
        TransactionLine.item_code,
        TransactionLine.description,
        TransactionLine.department_code,
    ).order_by(desc(sort_col)).limit(limit)

    rows = query.all()
    result_rows = []
    for rank, r in enumerate(rows, start=1):
        dept_code = r.department_code or "99"
        result_rows.append({
            "rank": rank,
            "item_code": r.item_code,
            "description": r.description,
            "department": DEPARTMENT_NAMES.get(dept_code, f"Dept {dept_code}"),
            "units_sold": int(r.total_qty or 0),
            "total_revenue": str(_dec(r.total_revenue)),
        })

    return {
        "tool": "top_items_by_sales",
        "store_id": store_id or "All Stores",
        "date_range": f"{start_date} to {end_date}",
        "sorted_by": order_by,
        "columns": ["rank", "item_code", "description", "department", "units_sold", "total_revenue"],
        "rows": result_rows,
    }


# --- 4. tender_breakdown ---
def tender_breakdown(
    db: Session,
    start_date: date,
    end_date: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Payment method breakdown: CASH, CARD, MOBILE, CHECK, ACCOUNT."""
    query = (
        db.query(
            Tender.tender_type,
            func.count(Tender.id).label("txn_count"),
            func.sum(Tender.amount).label("total_amount"),
        )
        .join(Transaction, Tender.transaction_id == Transaction.id)
        .filter(
            Transaction.business_date >= start_date,
            Transaction.business_date <= end_date,
            Transaction.status != "CANCELLED",
        )
    )
    if store_id:
        query = query.filter(Transaction.store_id == store_id)

    query = query.group_by(Tender.tender_type).order_by(desc("total_amount"))
    rows = query.all()

    total_collected = sum((_dec(r.total_amount) for r in rows), Decimal("0.00"))

    result_rows = []
    for r in rows:
        amount = _dec(r.total_amount)
        pct = ((amount / total_collected) * 100).quantize(Decimal("0.1")) if total_collected > 0 else Decimal("0.0")
        result_rows.append({
            "tender_type": r.tender_type,
            "transactions": int(r.txn_count or 0),
            "total_amount": str(amount),
            "share_pct": f"{pct}%",
        })

    return {
        "tool": "tender_breakdown",
        "store_id": store_id or "All Stores",
        "date_range": f"{start_date} to {end_date}",
        "total_collected": str(total_collected),
        "columns": ["tender_type", "transactions", "total_amount", "share_pct"],
        "rows": result_rows,
    }


# --- 5. void_counts_by_staff ---
def void_counts_by_staff(
    db: Session,
    start_date: date,
    end_date: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Void rates, voided items, and void dollar amounts grouped by staff member."""
    # Query all staff transactions
    all_staff = (
        db.query(Transaction.staff_id, func.count(Transaction.id).label("total_txns"))
        .filter(Transaction.business_date >= start_date, Transaction.business_date <= end_date)
    )
    if store_id:
        all_staff = all_staff.filter(Transaction.store_id == store_id)
    all_staff = all_staff.group_by(Transaction.staff_id).all()

    # Cancelled transactions
    cancelled_map = {}
    cq = (
        db.query(
            Transaction.staff_id,
            func.count(Transaction.id).label("cancel_count"),
            func.sum(Transaction.grand_total).label("cancel_amount")
        )
        .filter(
            Transaction.business_date >= start_date,
            Transaction.business_date <= end_date,
            Transaction.status == "CANCELLED"
        )
    )
    if store_id:
        cq = cq.filter(Transaction.store_id == store_id)
    for r in cq.group_by(Transaction.staff_id).all():
        cancelled_map[r.staff_id] = (int(r.cancel_count or 0), _dec(r.cancel_amount))

    # Voided individual lines
    vi_q = (
        db.query(
            Transaction.staff_id,
            func.count(TransactionLine.id).label("void_line_count"),
            func.sum(TransactionLine.extended_amount).label("void_line_amount")
        )
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .filter(
            Transaction.business_date >= start_date,
            Transaction.business_date <= end_date,
            TransactionLine.is_voided.is_(True)
        )
    )
    if store_id:
        vi_q = vi_q.filter(Transaction.store_id == store_id)
    void_lines_map = {}
    for r in vi_q.group_by(Transaction.staff_id).all():
        void_lines_map[r.staff_id] = (int(r.void_line_count or 0), _dec(r.void_line_amount))

    result_rows = []
    for r in all_staff:
        sid = r.staff_id or "UNKNOWN"
        total = int(r.total_txns or 0)
        c_txns, c_amount = cancelled_map.get(sid, (0, Decimal("0.00")))
        v_lines, v_lines_amt = void_lines_map.get(sid, (0, Decimal("0.00")))
        void_rate = ((Decimal(c_txns) / Decimal(total)) * 100).quantize(Decimal("0.1")) if total > 0 else Decimal("0.0")

        result_rows.append({
            "staff_id": sid,
            "total_transactions": total,
            "cancelled_transactions": c_txns,
            "voided_lines": v_lines,
            "total_void_value": str(c_amount + v_lines_amt),
            "void_rate": f"{void_rate}%",
        })

    result_rows.sort(key=lambda x: Decimal(x["total_void_value"]), reverse=True)

    return {
        "tool": "void_counts_by_staff",
        "store_id": store_id or "All Stores",
        "date_range": f"{start_date} to {end_date}",
        "columns": ["staff_id", "total_transactions", "cancelled_transactions", "voided_lines", "total_void_value", "void_rate"],
        "rows": result_rows,
    }


# --- 6. hourly_sales_pattern ---
def hourly_sales_pattern(
    db: Session,
    date_val: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Analyzes customer traffic and sales revenue per hour of the day (00:00 to 23:00)."""
    txns = (
        db.query(Transaction.ended_at, Transaction.grand_total)
        .filter(
            Transaction.business_date == date_val,
            Transaction.status != "CANCELLED",
        )
    )
    if store_id:
        txns = txns.filter(Transaction.store_id == store_id)

    hour_counts = {h: 0 for h in range(24)}
    hour_revenues = {h: Decimal("0.00") for h in range(24)}

    for t in txns.all():
        if t.ended_at:
            h = t.ended_at.hour
            hour_counts[h] += 1
            hour_revenues[h] += _dec(t.grand_total)

    result_rows = []
    max_rev = max(hour_revenues.values()) if hour_revenues else Decimal("0.00")
    for h in range(6, 23):  # Operating store hours 6 AM to 10 PM
        rev = hour_revenues[h]
        cnt = hour_counts[h]
        is_peak = (rev == max_rev and rev > 0)
        result_rows.append({
            "hour": f"{h:02d}:00 - {h:02d}:59",
            "transactions": cnt,
            "net_revenue": str(rev),
            "status": "PEAK HOUR" if is_peak else ("BUSY" if rev > (max_rev * Decimal("0.75")) else "NORMAL"),
        })

    return {
        "tool": "hourly_sales_pattern",
        "store_id": store_id or "All Stores",
        "date": str(date_val),
        "columns": ["hour", "transactions", "net_revenue", "status"],
        "rows": result_rows,
    }


# --- 7. reconciliation_status_summary ---
def reconciliation_status_summary(
    db: Session,
    start_date: date,
    end_date: date,
    store_id: Optional[str] = None
) -> Dict[str, Any]:
    """Summarizes End-of-Day cash/EOD reconciliations, discrepancies, and audit flags."""
    query = (
        db.query(ReconciliationLog)
        .filter(
            ReconciliationLog.business_date >= start_date,
            ReconciliationLog.business_date <= end_date,
        )
    )
    if store_id:
        query = query.filter(ReconciliationLog.store_id == store_id)

    query = query.order_by(desc(ReconciliationLog.business_date), ReconciliationLog.store_id)
    logs = query.all()

    result_rows = []
    for l in logs:
        result_rows.append({
            "date": str(l.business_date),
            "store_id": l.store_id,
            "reconciliation_type": l.reconciliation_type,
            "status": l.status,
            "hub_reported": str(_dec(l.hub_reported_value)),
            "computed": str(_dec(l.computed_value)),
            "discrepancy": str(_dec(l.discrepancy_amount)),
            "notes": l.anomaly_notes or "OK",
        })

    return {
        "tool": "reconciliation_status_summary",
        "store_id": store_id or "All Stores",
        "date_range": f"{start_date} to {end_date}",
        "columns": ["date", "store_id", "reconciliation_type", "status", "hub_reported", "computed", "discrepancy", "notes"],
        "rows": result_rows,
    }


# --- 8. business_account_usage ---
def business_account_usage(
    db: Session,
    start_date: date,
    end_date: date,
    account_id: Optional[str] = None
) -> Dict[str, Any]:
    """Tracks house account usage, charge volume, and balances from Tenders."""
    query = db.query(BusinessAccount)
    if account_id:
        query = query.filter(BusinessAccount.account_id == account_id)

    accounts = query.all()
    result_rows = []

    for acc in accounts:
        # Sum charges during date range from Tender table
        charges_q = (
            db.query(
                func.count(Tender.id).label("charge_count"),
                func.sum(Tender.amount).label("total_charges")
            )
            .join(Transaction, Tender.transaction_id == Transaction.id)
            .filter(
                Tender.account_id == acc.account_id,
                Transaction.business_date >= start_date,
                Transaction.business_date <= end_date,
                Transaction.status != "CANCELLED",
            )
        )
        ch_res = charges_q.one()
        ch_count = int(ch_res.charge_count or 0)
        ch_total = _dec(ch_res.total_charges)

        # Calculate current total balance from all Tender charges
        all_charges = (
            db.query(func.coalesce(func.sum(Tender.amount), Decimal("0.00")))
            .filter(
                Tender.account_id == acc.account_id,
                Tender.tender_type == "ACCOUNT"
            )
            .scalar()
        )
        current_balance = _dec(all_charges)

        result_rows.append({
            "account_id": acc.account_id,
            "business_name": acc.business_name,
            "credit_limit": str(_dec(acc.credit_limit)),
            "current_balance": str(current_balance),
            "period_charges_count": ch_count,
            "period_charges_total": str(ch_total),
            "status": acc.status,
        })

    return {
        "tool": "business_account_usage",
        "account_id": account_id or "All Accounts",
        "date_range": f"{start_date} to {end_date}",
        "columns": ["account_id", "business_name", "credit_limit", "current_balance", "period_charges_count", "period_charges_total", "status"],
        "rows": result_rows,
    }
