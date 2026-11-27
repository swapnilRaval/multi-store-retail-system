import os
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR
from typing import List, Optional, Dict, Any, Tuple
from fastapi import HTTPException
from sqlalchemy import func, or_, and_, desc, distinct
from sqlalchemy.orm import Session

from platform.db.models import (
    Store, Device, Staff, Department, Item,
    Transaction, TransactionLine, TransactionTax, Tender, CashDrop,
    ProcessedFile, PriceChange, BusinessAccount
)
from platform.api.schemas import (
    format_decimal_2, format_decimal_3,
    HeadlineFiguresResponse, HourlySalesPoint,
    TenderBreakdownItem, DepartmentBreakdownItem,
    WatchListItem, WatchListResponse,
    TransactionDetailResponse, TransactionLineDetail, TransactionTenderDetail, TransactionTaxDetail,
    TransactionSummaryItem, TransactionSearchResponse,
    StoreResponse, LatestStoreDateResponse,
    ItemListItem, PriceListResponse,
    BulkPriceRulePreviewRequest, BulkPriceChangePreviewItem, BulkPriceRulePreviewResponse,
    PriceChangeItemInput, SubmitPriceChangeRequest, FixAndResendPriceChangeRequest,
    PriceChangeResponse, PriceChangesListResponse,
    BusinessAccountItem, BusinessAccountChargeItem, BusinessAccountStatementResponse
)


def get_all_stores(db: Session) -> List[StoreResponse]:
    stores = db.query(Store).order_by(Store.store_id).all()
    return [
        StoreResponse(
            store_id=s.store_id,
            name=s.name,
            city=s.city,
            state=s.state,
            timezone=s.timezone
        ) for s in stores
    ]


def get_available_dates_for_store(db: Session, store_id: str) -> List[date]:
    rows = (
        db.query(distinct(Transaction.business_date))
        .filter(Transaction.store_id == store_id)
        .order_by(desc(Transaction.business_date))
        .all()
    )
    return [r[0] for r in rows if r[0] is not None]


def get_latest_store_and_date(db: Session) -> Optional[LatestStoreDateResponse]:
    latest_tx = (
        db.query(Transaction.store_id, Transaction.business_date)
        .order_by(desc(Transaction.business_date), desc(Transaction.started_at))
        .first()
    )
    if latest_tx and latest_tx.business_date:
        return LatestStoreDateResponse(store_id=latest_tx.store_id, business_date=latest_tx.business_date)

    # Fallback to first store and current date if empty
    first_store = db.query(Store.store_id).order_by(Store.store_id).first()
    if first_store:
        return LatestStoreDateResponse(store_id=first_store.store_id, business_date=date.today())
    return None


def get_headline_figures(db: Session, store_id: str, business_date: date) -> HeadlineFiguresResponse:
    """
    Computes headline metrics strictly with Decimal:
    - Total Sales: sum of net_sales for completed SALE + REFUND (pre-tax, non-voided)
    - Counter Sales: completed sales/refunds on COUNTER devices
    - Self-Checkout Sales: completed sales/refunds on SELF_CHECKOUT devices
    - Transaction Count: count of completed SALE transactions (purchasing visits)
    - Average Basket: Total Sales / Transaction Count
    - Gift Card Loads: sum of gift card loads (money received, NOT sales)
    - Flagged Count: transactions flagged for review
    """
    base_filter = and_(
        Transaction.store_id == store_id,
        Transaction.business_date == business_date
    )

    # 1. Total Net Sales & Gift Card Loads for COMPLETED sales and refunds
    totals_row = (
        db.query(
            func.coalesce(func.sum(Transaction.net_sales), Decimal("0.00")).label("total_sales"),
            func.coalesce(func.sum(Transaction.gift_card_loads), Decimal("0.00")).label("gift_card_loads")
        )
        .filter(base_filter)
        .filter(Transaction.status == "COMPLETED")
        .filter(Transaction.type.in_(["SALE", "REFUND"]))
        .first()
    )
    total_sales = totals_row.total_sales if totals_row else Decimal("0.00")
    gift_card_loads = totals_row.gift_card_loads if totals_row else Decimal("0.00")

    # 2. Transaction Count (qualifying customer purchase visits)
    tx_count_row = (
        db.query(func.count(Transaction.id))
        .filter(base_filter)
        .filter(Transaction.status == "COMPLETED")
        .filter(Transaction.type == "SALE")
        .scalar()
    )
    transaction_count = int(tx_count_row or 0)

    # 3. Average Basket = Total Sales / Transaction Count
    if transaction_count > 0:
        avg_basket = total_sales / Decimal(transaction_count)
    else:
        avg_basket = Decimal("0.00")

    # 4. Device breakdown: Counter vs. Self-Checkout
    device_sales_rows = (
        db.query(
            Device.device_type,
            func.coalesce(func.sum(Transaction.net_sales), Decimal("0.00"))
        )
        .outerjoin(Device, and_(Transaction.store_id == Device.store_id, Transaction.device_id == Device.device_id))
        .filter(base_filter)
        .filter(Transaction.status == "COMPLETED")
        .filter(Transaction.type.in_(["SALE", "REFUND"]))
        .group_by(Device.device_type)
        .all()
    )

    counter_sales = Decimal("0.00")
    self_checkout_sales = Decimal("0.00")
    for dev_type, amount in device_sales_rows:
        if dev_type == "COUNTER":
            counter_sales += amount
        elif dev_type == "SELF_CHECKOUT":
            self_checkout_sales += amount
        else:
            # Fallback based on device_id prefix if device master record was missing
            # Registers R1, R2 are COUNTER; K1, K2 are SELF_CHECKOUT
            pass

    # If devices weren't joined, also check raw device_id prefixes
    if counter_sales == Decimal("0.00") and self_checkout_sales == Decimal("0.00") and total_sales != Decimal("0.00"):
        raw_rows = (
            db.query(
                Transaction.device_id,
                func.coalesce(func.sum(Transaction.net_sales), Decimal("0.00"))
            )
            .filter(base_filter)
            .filter(Transaction.status == "COMPLETED")
            .filter(Transaction.type.in_(["SALE", "REFUND"]))
            .group_by(Transaction.device_id)
            .all()
        )
        for dev_id, amount in raw_rows:
            if dev_id.startswith("R"):
                counter_sales += amount
            elif dev_id.startswith("K"):
                self_checkout_sales += amount

    # 5. Flagged transactions count
    flagged_count = (
        db.query(func.count(Transaction.id))
        .filter(base_filter)
        .filter(Transaction.is_flagged_for_review == True)
        .scalar()
    ) or 0

    return HeadlineFiguresResponse(
        store_id=store_id,
        business_date=business_date,
        total_sales=format_decimal_2(total_sales),
        counter_sales=format_decimal_2(counter_sales),
        self_checkout_sales=format_decimal_2(self_checkout_sales),
        transaction_count=transaction_count,
        average_basket=format_decimal_2(avg_basket),
        gift_card_loads=format_decimal_2(gift_card_loads),
        flagged_count=flagged_count,
        last_updated=datetime.now(timezone.utc)
    )


def get_sales_by_hour(db: Session, store_id: str, business_date: date) -> List[HourlySalesPoint]:
    """
    Computes hourly sales distribution for the store and date.
    Extracts hour from started_at.
    """
    txs = (
        db.query(Transaction.started_at, Transaction.net_sales)
        .filter(Transaction.store_id == store_id)
        .filter(Transaction.business_date == business_date)
        .filter(Transaction.status == "COMPLETED")
        .filter(Transaction.type.in_(["SALE", "REFUND"]))
        .all()
    )

    # Initialize buckets for business hours 06:00 to 22:00
    buckets: Dict[int, Dict[str, Any]] = {
        h: {"sales": Decimal("0.00"), "count": 0} for h in range(6, 23)
    }

    for started_at, net_sales in txs:
        if started_at:
            h = started_at.hour
            if h in buckets:
                buckets[h]["sales"] += net_sales or Decimal("0.00")
                buckets[h]["count"] += 1
            elif h < 6:
                buckets[6]["sales"] += net_sales or Decimal("0.00")
                buckets[6]["count"] += 1
            else:
                buckets[22]["sales"] += net_sales or Decimal("0.00")
                buckets[22]["count"] += 1

    return [
        HourlySalesPoint(
            hour=f"{h:02d}:00",
            sales=format_decimal_2(buckets[h]["sales"]),
            transaction_count=buckets[h]["count"]
        )
        for h in sorted(buckets.keys())
    ]


def get_tenders_breakdown(db: Session, store_id: str, business_date: date) -> List[TenderBreakdownItem]:
    """
    Dynamically derives all tender types present in the database.
    """
    rows = (
        db.query(
            Tender.tender_type,
            func.coalesce(func.sum(Tender.amount), Decimal("0.00")).label("total_amount"),
            func.count(distinct(Tender.transaction_id)).label("tx_count")
        )
        .join(Transaction, Tender.transaction_id == Transaction.id)
        .filter(Transaction.store_id == store_id)
        .filter(Transaction.business_date == business_date)
        .filter(Transaction.status == "COMPLETED")
        .group_by(Tender.tender_type)
        .order_by(desc("total_amount"))
        .all()
    )

    total_sum = sum((r.total_amount for r in rows), Decimal("0.00"))

    result = []
    for r in rows:
        pct = (r.total_amount / total_sum * Decimal("100.00")) if total_sum > Decimal("0.00") else Decimal("0.00")
        result.append(
            TenderBreakdownItem(
                tender_type=r.tender_type,
                total_amount=format_decimal_2(r.total_amount),
                transaction_count=r.tx_count,
                percentage=format_decimal_2(pct)
            )
        )
    return result


def get_departments_breakdown(db: Session, store_id: str, business_date: date) -> List[DepartmentBreakdownItem]:
    """
    Computes department breakdown of quantity and sales.
    Excludes voided lines and non-item lines.
    """
    rows = (
        db.query(
            TransactionLine.department_code,
            Department.name.label("department_name"),
            func.coalesce(func.sum(TransactionLine.quantity), Decimal("0.000")).label("total_qty"),
            func.coalesce(func.sum(TransactionLine.extended_amount), Decimal("0.00")).label("total_sales")
        )
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .outerjoin(Department, TransactionLine.department_code == Department.code)
        .filter(Transaction.store_id == store_id)
        .filter(Transaction.business_date == business_date)
        .filter(Transaction.status == "COMPLETED")
        .filter(TransactionLine.is_voided == False)
        .filter(TransactionLine.line_type == "ITEM")
        .group_by(TransactionLine.department_code, Department.name)
        .order_by(desc("total_sales"))
        .all()
    )

    total_dept_sales = sum((r.total_sales for r in rows), Decimal("0.00"))

    result = []
    for r in rows:
        pct = (r.total_sales / total_dept_sales * Decimal("100.00")) if total_dept_sales > Decimal("0.00") else Decimal("0.00")
        dept_name = r.department_name or f"Dept {r.department_code or 'Unknown'}"
        result.append(
            DepartmentBreakdownItem(
                department_code=r.department_code or "??",
                department_name=dept_name,
                quantity=format_decimal_3(r.total_qty),
                sales=format_decimal_2(r.total_sales),
                percentage=format_decimal_2(pct)
            )
        )
    return result


def get_watch_list(db: Session, store_id: str, business_date: date, page: int = 1, limit: int = 20) -> WatchListResponse:
    """
    Watch list containing exceptions, voids, cancelled transactions, refunds,
    no-sales, cash drops, and flagged records. Newest first.
    """
    # Find transaction IDs that have voided lines
    void_tx_ids = (
        db.query(distinct(TransactionLine.transaction_id))
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .filter(Transaction.store_id == store_id)
        .filter(Transaction.business_date == business_date)
        .filter(TransactionLine.is_voided == True)
    ).scalar_subquery()

    query = (
        db.query(Transaction)
        .filter(Transaction.store_id == store_id)
        .filter(Transaction.business_date == business_date)
        .filter(
            or_(
                Transaction.type.in_(["REFUND", "NO_SALE", "CASH_DROP"]),
                Transaction.status == "CANCELLED",
                Transaction.is_flagged_for_review == True,
                Transaction.id.in_(void_tx_ids)
            )
        )
        .order_by(desc(Transaction.started_at))
    )

    total = query.count()
    offset = (page - 1) * limit
    txs = query.offset(offset).limit(limit).all()

    items = []
    for tx in txs:
        reasons = []
        if tx.type == "REFUND":
            reasons.append("Refund")
        elif tx.type == "NO_SALE":
            reasons.append("No-Sale (Drawer Opened)")
        elif tx.type == "CASH_DROP":
            reasons.append("Cash Safe Drop")

        if tx.status == "CANCELLED":
            reasons.append("Transaction Cancelled")

        # Check voided lines
        has_voids = any(line.is_voided for line in tx.lines)
        if has_voids:
            void_count = sum(1 for line in tx.lines if line.is_voided)
            reasons.append(f"{void_count} Voided Line{'s' if void_count > 1 else ''}")

        if tx.is_flagged_for_review:
            reasons.append(f"Flagged: {tx.flag_reason or 'Needs Review'}")

        items.append(
            WatchListItem(
                id=tx.id,
                sequence_no=tx.sequence_no,
                business_date=tx.business_date,
                type=tx.type,
                status=tx.status,
                device_id=tx.device_id,
                staff_id=tx.staff_id,
                timestamp=tx.started_at,
                amount=format_decimal_2(tx.grand_total),
                watch_reasons=reasons,
                is_flagged=tx.is_flagged_for_review,
                flag_reason=tx.flag_reason
            )
        )

    pages = (total + limit - 1) // limit if limit > 0 else 1

    return WatchListResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        pages=pages
    )


def search_transactions(
    db: Session,
    store_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    department_code: Optional[str] = None,
    tender_type: Optional[str] = None,
    event_type: Optional[str] = None,
    device_id: Optional[str] = None,
    staff_id: Optional[str] = None,
    is_flagged: Optional[bool] = None,
    page: int = 1,
    limit: int = 25
) -> TransactionSearchResponse:
    query = db.query(Transaction)

    if store_id:
        query = query.filter(Transaction.store_id == store_id)
    if date_from:
        query = query.filter(Transaction.business_date >= date_from)
    if date_to:
        query = query.filter(Transaction.business_date <= date_to)
    if event_type:
        if event_type == "CANCELLED":
            query = query.filter(Transaction.status == "CANCELLED")
        else:
            query = query.filter(Transaction.type == event_type)
    if device_id:
        query = query.filter(Transaction.device_id == device_id)
    if staff_id:
        query = query.filter(Transaction.staff_id == staff_id)
    if is_flagged is not None:
        query = query.filter(Transaction.is_flagged_for_review == is_flagged)

    if department_code:
        dept_txs = (
            db.query(distinct(TransactionLine.transaction_id))
            .filter(TransactionLine.department_code == department_code)
        ).scalar_subquery()
        query = query.filter(Transaction.id.in_(dept_txs))

    if tender_type:
        tender_txs = (
            db.query(distinct(Tender.transaction_id))
            .filter(Tender.tender_type == tender_type)
        ).scalar_subquery()
        query = query.filter(Transaction.id.in_(tender_txs))

    total = query.count()
    offset = (page - 1) * limit
    txs = query.order_by(desc(Transaction.business_date), desc(Transaction.started_at)).offset(offset).limit(limit).all()

    items = [
        TransactionSummaryItem(
            id=tx.id,
            store_id=tx.store_id,
            sequence_no=tx.sequence_no,
            business_date=tx.business_date,
            type=tx.type,
            status=tx.status,
            device_id=tx.device_id,
            staff_id=tx.staff_id,
            started_at=tx.started_at,
            net_sales=format_decimal_2(tx.net_sales),
            grand_total=format_decimal_2(tx.grand_total),
            is_flagged_for_review=tx.is_flagged_for_review,
            flag_reason=tx.flag_reason
        )
        for tx in txs
    ]

    pages = (total + limit - 1) // limit if limit > 0 else 1
    return TransactionSearchResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        pages=pages
    )


def get_transaction_detail(db: Session, transaction_id: int) -> Optional[TransactionDetailResponse]:
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not tx:
        return None

    # Resolve device and staff names
    device = db.query(Device).filter_by(store_id=tx.store_id, device_id=tx.device_id).first()
    staff = db.query(Staff).filter_by(store_id=tx.store_id, staff_id=tx.staff_id).first()

    lines = [
        TransactionLineDetail(
            line_no=l.line_no,
            line_type=l.line_type,
            item_code=l.item_code,
            variant_code=l.variant_code,
            description=l.description,
            department_code=l.department_code,
            quantity=format_decimal_3(l.quantity),
            unit_price=format_decimal_2(l.unit_price),
            extended_amount=format_decimal_2(l.extended_amount),
            tax_group=l.tax_group,
            is_voided=l.is_voided,
            is_flagged=l.is_flagged_for_review,
            flag_reason=l.flag_reason
        )
        for l in sorted(tx.lines, key=lambda x: x.line_no)
    ]

    tenders = [
        TransactionTenderDetail(
            tender_type=t.tender_type,
            amount=format_decimal_2(t.amount),
            tendered=format_decimal_2(t.tendered) if t.tendered is not None else None,
            change=format_decimal_2(t.change) if t.change is not None else None,
            card_type=t.card_type,
            card_last4=t.card_last4,
            wallet_type=t.wallet_type,
            account_id=t.account_id
        )
        for t in tx.tenders
    ]

    taxes = [
        TransactionTaxDetail(
            tax_group=tx_tax.tax_group,
            taxable_amount=format_decimal_2(tx_tax.taxable_amount),
            tax_amount=format_decimal_2(tx_tax.tax_amount)
        )
        for tx_tax in tx.taxes
    ]

    return TransactionDetailResponse(
        id=tx.id,
        store_id=tx.store_id,
        sequence_no=tx.sequence_no,
        business_date=tx.business_date,
        batch_seq=tx.batch_seq,
        type=tx.type,
        status=tx.status,
        device_id=tx.device_id,
        device_type=device.device_type if device else None,
        staff_id=tx.staff_id,
        staff_name=staff.name if staff else None,
        shift_no=tx.shift_no,
        started_at=tx.started_at,
        ended_at=tx.ended_at,
        original_sequence_no=tx.original_sequence_no,
        net_sales=format_decimal_2(tx.net_sales),
        tax_total=format_decimal_2(tx.tax_total),
        gift_card_loads=format_decimal_2(tx.gift_card_loads),
        grand_total=format_decimal_2(tx.grand_total),
        is_flagged_for_review=tx.is_flagged_for_review,
        flag_reason=tx.flag_reason,
        lines=lines,
        tenders=tenders,
        taxes=taxes
    )


# ==============================================================================
# Phase 5: Price List, Bulk Changes, Change Pipeline & Business Accounts
# ==============================================================================

def apply_price_rule(old_price: Decimal, rule_type: str, delta: Decimal, rounding_rule: str) -> Decimal:
    """
    Applies a price change rule with exact decimal arithmetic.
    rule_type: 'PERCENTAGE' or 'FIXED'
    rounding_rule: 'NONE', 'NEAREST_99', 'NEAREST_49', 'NEAREST_95', 'ROUND_CENTS'
    """
    if rule_type.upper() == "PERCENTAGE":
        multiplier = Decimal("1") + (delta / Decimal("100"))
        raw_price = old_price * multiplier
    elif rule_type.upper() == "FIXED":
        raw_price = old_price + delta
    else:
        raise ValueError(f"Unknown rule_type: {rule_type}")

    rule = rounding_rule.upper()
    if rule == "NONE":
        res = raw_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    elif rule == "ROUND_CENTS":  # Nearest integer dollar (.00)
        res = raw_price.quantize(Decimal("1.00"), rounding=ROUND_HALF_UP)
    elif rule in ("NEAREST_99", "NEAREST_49", "NEAREST_95"):
        target_cents = Decimal("0.99") if rule == "NEAREST_99" else (Decimal("0.49") if rule == "NEAREST_49" else Decimal("0.95"))
        floor_val = raw_price.to_integral_value(rounding=ROUND_FLOOR)
        c1 = floor_val - Decimal("1") + target_cents
        c2 = floor_val + target_cents
        c3 = floor_val + Decimal("1") + target_cents
        candidates = [c for c in (c1, c2, c3) if c > Decimal("0")]
        if not candidates:
            res = target_cents
        else:
            # Pick candidate with minimal absolute distance to raw_price; tie break upward
            res = min(candidates, key=lambda c: (abs(c - raw_price), -c))
    else:
        res = raw_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Bounds enforcement per spec E318 (price > 0.00 and <= 999.99)
    if res <= Decimal("0.00"):
        res = Decimal("0.01")
    elif res > Decimal("999.99"):
        res = Decimal("999.99")
    return res.quantize(Decimal("0.01"))


def get_price_list(
    db: Session,
    store_id: Optional[str] = None,
    department_code: Optional[str] = None,
    search: Optional[str] = None,
    active_only: bool = False,
    page: int = 1,
    limit: int = 50
) -> PriceListResponse:
    query = (
        db.query(Item, Department.name.label("department_name"))
        .outerjoin(Department, Item.department_code == Department.code)
    )

    if department_code:
        query = query.filter(Item.department_code == department_code)
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(or_(Item.item_code.ilike(s), Item.description.ilike(s)))
    if active_only:
        query = query.filter(Item.active == True)

    total = query.count()
    rows = query.order_by(Item.department_code, Item.item_code, Item.variant_code).offset((page - 1) * limit).limit(limit).all()

    # Check for in-flight pending changes
    pending_map = {}
    pending_changes = db.query(PriceChange).filter_by(status="PENDING").all()
    for pc in pending_changes:
        if pc.payload:
            for p_item in pc.payload:
                c = p_item.get("code") or p_item.get("item_code")
                v = p_item.get("variant") or p_item.get("variant_code", "000")
                if c and "price" in p_item and p_item["price"] is not None:
                    pending_map[(str(c), str(v))] = (str(p_item["price"]), pc.change_id)

    items = []
    for item, dept_name in rows:
        p_info = pending_map.get((item.item_code, item.variant_code))
        pending_p = format_decimal_2(Decimal(p_info[0])) if p_info else None
        pending_cid = p_info[1] if p_info else None

        items.append(ItemListItem(
            item_code=item.item_code,
            variant_code=item.variant_code,
            description=item.description,
            department_code=item.department_code,
            department_name=dept_name or item.department_code,
            price=format_decimal_2(item.price),
            pending_price=pending_p,
            pending_change_id=pending_cid,
            tax_group=item.tax_group,
            min_age=item.min_age or 0,
            unit=item.unit or "EA",
            containers=item.containers or 1,
            active=bool(item.active),
            is_known_master=bool(item.is_known_master)
        ))

    pages = (total + limit - 1) // limit if limit > 0 else 1
    return PriceListResponse(items=items, total=total, page=page, limit=limit, pages=pages)


def preview_bulk_price_change(
    db: Session,
    store_id: str,
    department_code: Optional[str],
    rule_type: str,
    delta: Decimal,
    rounding_rule: str
) -> BulkPriceRulePreviewResponse:
    query = db.query(Item).filter(Item.active == True)
    if department_code:
        query = query.filter(Item.department_code == department_code)

    items = query.order_by(Item.department_code, Item.item_code).all()
    preview_items = []
    for it in items:
        old_price = it.price or Decimal("0.00")
        new_price = apply_price_rule(old_price, rule_type, delta, rounding_rule)
        diff = new_price - old_price
        diff_str = f"+{format_decimal_2(diff)}" if diff >= 0 else format_decimal_2(diff)
        preview_items.append(BulkPriceChangePreviewItem(
            item_code=it.item_code,
            variant_code=it.variant_code,
            description=it.description or "",
            department_code=it.department_code or "",
            old_price=format_decimal_2(old_price),
            new_price=format_decimal_2(new_price),
            delta=diff_str
        ))

    return BulkPriceRulePreviewResponse(items=preview_items, total_affected=len(preview_items))


def generate_change_id(db: Session) -> str:
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"CHG-{today_str}-"
    max_seq = 0

    # 1. Check existing in DB
    existing = db.query(PriceChange.change_id).filter(PriceChange.change_id.like(f"{prefix}%")).all()
    for row in existing:
        cid = row[0] if isinstance(row, tuple) else getattr(row, "change_id", str(row))
        parts = cid.split("-")
        if len(parts) >= 3 and parts[2].isdigit():
            max_seq = max(max_seq, int(parts[2]))

    # 2. Check existing on disk (inbox, inbox/processed, outbox)
    inbox_dir = get_default_inbox_dir()
    search_dirs = [
        inbox_dir,
        os.path.join(inbox_dir, "processed"),
        os.path.abspath(os.path.join(inbox_dir, "..", "outbox"))
    ]
    for d in search_dirs:
        if os.path.exists(d):
            for fn in os.listdir(d):
                if today_str in fn:
                    # Match pattern CHG-YYYYMMDD-XXXX
                    m = re.search(rf"{today_str}-(\d{{4}})", fn)
                    if m:
                        max_seq = max(max_seq, int(m.group(1)))

    next_seq = max_seq + 1
    return f"{prefix}{next_seq:04d}"


def get_default_inbox_dir() -> str:
    env_inbox = os.environ.get("INBOX_DIR")
    if env_inbox and os.path.exists(env_inbox):
        return env_inbox
    # Walk up to find data_package/inbox
    curr = os.path.abspath(os.path.dirname(__file__))
    while curr and os.path.splitdrive(curr)[1] != "\\":
        cand = os.path.join(curr, "data_package", "inbox")
        if os.path.exists(cand):
            return cand
        parent = os.path.dirname(curr)
        if parent == curr:
            break
        curr = parent
    fallback = os.path.abspath("data_package/inbox")
    os.makedirs(fallback, exist_ok=True)
    return fallback


def write_change_file_to_inbox(
    change_id: str,
    store_id: str,
    items: List[Dict[str, Any]],
    inbox_dir: Optional[str] = None
) -> Tuple[str, str]:
    target_dir = inbox_dir or get_default_inbox_dir()
    os.makedirs(target_dir, exist_ok=True)

    created_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    # Generate XML
    root = ET.Element("ChangeFile", {
        "changeId": change_id,
        "storeId": store_id,
        "created": created_str
    })
    items_el = ET.SubElement(root, "Items")

    for it in items:
        action = it.get("action", "update")
        attrs = {
            "action": action,
            "code": str(it.get("code") or it.get("item_code", "")),
            "variant": str(it.get("variant") or it.get("variant_code", "000"))
        }
        if action == "update":
            if "price" in it and it["price"] is not None:
                attrs["price"] = f"{Decimal(str(it['price'])):.2f}"
            if "description" in it and it["description"]:
                attrs["description"] = str(it["description"])
        elif action == "add":
            attrs["description"] = str(it.get("description", ""))
            attrs["dept"] = str(it.get("dept") or it.get("department_code", "99"))
            attrs["price"] = f"{Decimal(str(it.get('price', '0.00'))):.2f}"
            attrs["taxGroup"] = str(it.get("tax_group") or it.get("taxGroup", "T0"))
            attrs["minAge"] = str(it.get("min_age", 0))
            attrs["unit"] = str(it.get("unit", "EA"))
            attrs["containers"] = str(it.get("containers", 1))
        elif action == "deactivate":
            pass

        ET.SubElement(items_el, "Item", attrs)

    xml_declaration = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml_body = ET.tostring(root, encoding="utf-8").decode("utf-8")
    full_xml = xml_declaration + xml_body

    # Atomic write: write to .tmp then rename to .xml
    tmp_path = os.path.join(target_dir, f"{change_id}.tmp")
    final_path = os.path.join(target_dir, f"{change_id}.xml")
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(full_xml)
    if os.path.exists(final_path):
        os.remove(final_path)
    os.rename(tmp_path, final_path)

    return final_path, full_xml


def submit_price_change(
    db: Session,
    store_id: str,
    items: List[PriceChangeItemInput],
    change_id: Optional[str] = None,
    inbox_dir: Optional[str] = None
) -> PriceChange:
    # CRITICAL IDEMPOTENCY RULE: If change_id already exists and is PENDING or APPLIED, reject resubmission
    if change_id:
        existing = db.query(PriceChange).filter_by(change_id=change_id).first()
        if existing and existing.status in ("PENDING", "APPLIED"):
            raise HTTPException(
                status_code=409,
                detail=f"Change {change_id} is already in state '{existing.status}'. Automatic or duplicate re-sending is strictly prohibited."
            )
    else:
        change_id = generate_change_id(db)

    payload_dicts = [i.model_dump(mode="json") for i in items]
    file_path, raw_xml = write_change_file_to_inbox(
        change_id=change_id,
        store_id=store_id,
        items=payload_dicts,
        inbox_dir=inbox_dir
    )

    pc = PriceChange(
        change_id=change_id,
        store_id=store_id,
        status="PENDING",
        sent_file_path=file_path,
        raw_xml=raw_xml,
        payload=payload_dicts,
        created_at=datetime.now(timezone.utc)
    )
    db.add(pc)
    db.commit()
    db.refresh(pc)
    return pc


def list_price_changes(
    db: Session,
    store_id: Optional[str] = None,
    page: int = 1,
    limit: int = 20
) -> PriceChangesListResponse:
    query = db.query(PriceChange)
    if store_id:
        query = query.filter(PriceChange.store_id == store_id)

    total = query.count()
    rows = query.order_by(desc(PriceChange.created_at)).offset((page - 1) * limit).limit(limit).all()
    pages = (total + limit - 1) // limit if limit > 0 else 1

    items = [
        PriceChangeResponse(
            id=r.id,
            change_id=r.change_id,
            store_id=r.store_id,
            status=r.status,
            sent_file_path=r.sent_file_path,
            raw_xml=r.raw_xml,
            payload=r.payload,
            error_code=r.error_code,
            rejection_reason=r.rejection_reason,
            parent_change_id=r.parent_change_id,
            created_at=r.created_at,
            resolved_at=r.resolved_at
        ) for r in rows
    ]
    return PriceChangesListResponse(items=items, total=total, page=page, limit=limit, pages=pages)


def get_price_change(db: Session, change_id: str) -> Optional[PriceChangeResponse]:
    r = db.query(PriceChange).filter_by(change_id=change_id).first()
    if not r:
        return None
    return PriceChangeResponse(
        id=r.id,
        change_id=r.change_id,
        store_id=r.store_id,
        status=r.status,
        sent_file_path=r.sent_file_path,
        raw_xml=r.raw_xml,
        payload=r.payload,
        error_code=r.error_code,
        rejection_reason=r.rejection_reason,
        parent_change_id=r.parent_change_id,
        created_at=r.created_at,
        resolved_at=r.resolved_at
    )


def fix_and_resend_price_change(
    db: Session,
    original_change_id: str,
    corrected_items: List[PriceChangeItemInput],
    inbox_dir: Optional[str] = None
) -> PriceChangeResponse:
    orig = db.query(PriceChange).filter_by(change_id=original_change_id).first()
    if not orig:
        raise HTTPException(status_code=404, detail=f"Price change '{original_change_id}' not found.")
    if orig.status not in ("REJECTED", "PARTIAL"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot resend change with status '{orig.status}'. Only REJECTED or PARTIAL changes can be fixed and resent."
        )

    # Count how many resends exist for this parent
    resend_count = db.query(PriceChange).filter_by(parent_change_id=original_change_id).count()
    new_change_id = f"{original_change_id}-R{resend_count + 1}"

    payload_dicts = [i.model_dump(mode="json") for i in corrected_items]
    file_path, raw_xml = write_change_file_to_inbox(
        change_id=new_change_id,
        store_id=orig.store_id,
        items=payload_dicts,
        inbox_dir=inbox_dir
    )

    new_pc = PriceChange(
        change_id=new_change_id,
        store_id=orig.store_id,
        status="PENDING",
        sent_file_path=file_path,
        raw_xml=raw_xml,
        payload=payload_dicts,
        parent_change_id=original_change_id,
        created_at=datetime.now(timezone.utc)
    )
    db.add(new_pc)
    db.commit()
    db.refresh(new_pc)

    return PriceChangeResponse(
        id=new_pc.id,
        change_id=new_pc.change_id,
        store_id=new_pc.store_id,
        status=new_pc.status,
        sent_file_path=new_pc.sent_file_path,
        raw_xml=new_pc.raw_xml,
        payload=new_pc.payload,
        error_code=new_pc.error_code,
        rejection_reason=new_pc.rejection_reason,
        parent_change_id=new_pc.parent_change_id,
        created_at=new_pc.created_at,
        resolved_at=new_pc.resolved_at
    )


# --- Business Accounts Services ---

def get_business_accounts(db: Session) -> List[BusinessAccountItem]:
    accounts = db.query(BusinessAccount).order_by(BusinessAccount.account_id).all()
    results = []
    for acct in accounts:
        # Sum charges from Tender table
        charges_sum = (
            db.query(func.coalesce(func.sum(Tender.amount), Decimal("0.00")))
            .filter(
                Tender.account_id == acct.account_id,
                Tender.tender_type == "ACCOUNT"
            )
            .scalar()
        )
        current_balance = Decimal(charges_sum)
        credit_limit = acct.credit_limit or Decimal("0.00")
        available_credit = credit_limit - current_balance

        results.append(BusinessAccountItem(
            account_id=acct.account_id,
            business_name=acct.business_name,
            home_store=acct.home_store,
            credit_limit=format_decimal_2(credit_limit),
            terms=acct.terms or "NET30",
            status=acct.status or "ACTIVE",
            current_balance=format_decimal_2(current_balance),
            available_credit=format_decimal_2(available_credit)
        ))
    return results


def get_business_account_statement(
    db: Session,
    account_id: str,
    year: int,
    month: int
) -> BusinessAccountStatementResponse:
    acct = db.query(BusinessAccount).filter_by(account_id=account_id).first()
    if not acct:
        raise HTTPException(status_code=404, detail=f"Business account '{account_id}' not found.")

    month_start = date(year, month, 1)
    if month == 12:
        month_end = date(year + 1, 1, 1)
    else:
        month_end = date(year, month + 1, 1)

    # Opening balance: sum of charges strictly prior to month_start
    opening_sum = (
        db.query(func.coalesce(func.sum(Tender.amount), Decimal("0.00")))
        .join(Transaction, Tender.transaction_id == Transaction.id)
        .filter(
            Tender.account_id == account_id,
            Tender.tender_type == "ACCOUNT",
            Transaction.business_date < month_start
        )
        .scalar()
    )
    opening_balance = Decimal(opening_sum)

    # Monthly charges
    charges_rows = (
        db.query(Tender, Transaction)
        .join(Transaction, Tender.transaction_id == Transaction.id)
        .filter(
            Tender.account_id == account_id,
            Tender.tender_type == "ACCOUNT",
            Transaction.business_date >= month_start,
            Transaction.business_date < month_end
        )
        .order_by(Transaction.business_date, Transaction.started_at)
        .all()
    )

    charge_items = []
    month_charges_sum = Decimal("0.00")
    for t, tx in charges_rows:
        month_charges_sum += t.amount
        charge_items.append(BusinessAccountChargeItem(
            transaction_id=tx.id,
            business_date=tx.business_date,
            sequence_no=tx.sequence_no,
            device_id=tx.device_id,
            store_id=tx.store_id,
            amount=format_decimal_2(t.amount)
        ))

    total_payments = Decimal("0.00")
    closing_balance = opening_balance + month_charges_sum - total_payments
    credit_limit = acct.credit_limit or Decimal("0.00")
    available_credit = credit_limit - closing_balance

    return BusinessAccountStatementResponse(
        account_id=acct.account_id,
        business_name=acct.business_name,
        home_store=acct.home_store,
        credit_limit=format_decimal_2(credit_limit),
        terms=acct.terms or "NET30",
        status=acct.status or "ACTIVE",
        year=year,
        month=month,
        opening_balance=format_decimal_2(opening_balance),
        total_charges=format_decimal_2(month_charges_sum),
        total_payments=format_decimal_2(total_payments),
        closing_balance=format_decimal_2(closing_balance),
        available_credit=format_decimal_2(available_credit),
        charges=charge_items
    )

