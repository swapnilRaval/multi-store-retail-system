import json
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, Optional

from shared.models import (
    CanonicalTransactionLog, CanonicalTransaction, CanonicalLine,
    CanonicalTax, CanonicalTender, CanonicalCashDrop,
    TransactionType, TransactionStatus, LineType, TenderType
)


def minor_to_decimal(minor_val: Optional[int]) -> Decimal:
    """Converts integer cents to exact 2-decimal Decimal."""
    if minor_val is None:
        return Decimal("0.00")
    return (Decimal(minor_val) / Decimal("100")).quantize(Decimal("0.01"))


def parse_v3_json(content: str) -> CanonicalTransactionLog:
    """Parses a v3 JSON TLOG file into the unified CanonicalTransactionLog model."""
    data = json.loads(content)

    store_id = data["store"]
    business_date = datetime.strptime(data["businessDay"], "%Y-%m-%d").date()
    batch_info = data.get("batch", {})
    batch_seq = int(batch_info.get("seq", 0))
    created_at = datetime.fromisoformat(batch_info["createdAt"])
    record_count = int(batch_info.get("records", 0))

    type_map = {
        "sale": TransactionType.SALE,
        "refund": TransactionType.REFUND,
        "no_sale": TransactionType.NO_SALE,
        "cash_drop": TransactionType.CASH_DROP
    }

    status_map = {
        "completed": TransactionStatus.COMPLETED,
        "cancelled": TransactionStatus.CANCELLED
    }

    transactions = []
    for tx_dict in data.get("transactions", []):
        seq = int(tx_dict["sequenceNo"])
        tx_type = type_map.get(tx_dict["kind"].lower(), TransactionType.SALE)
        status = status_map.get(tx_dict["state"].lower(), TransactionStatus.COMPLETED)
        device_id = tx_dict["terminal"]
        staff_id = str(tx_dict.get("operator", "0"))
        shift_no = int(tx_dict["shiftNo"])
        started_at = datetime.fromisoformat(tx_dict["startedAt"])
        ended_at = datetime.fromisoformat(tx_dict["endedAt"])

        original_seq = tx_dict.get("refundOf")
        if original_seq is not None:
            original_seq = int(original_seq)

        lines = []
        for l_dict in tx_dict.get("lines", []):
            line_no = int(l_dict["lineNo"])
            l_type_str = l_dict.get("lineType", "item").lower()

            if l_type_str == "item":
                # Normalize department code: e.g. "010" -> "10" for consistent lookup
                dept = l_dict.get("department")
                if dept is not None and dept.isdigit():
                    norm_dept = str(int(dept))
                else:
                    norm_dept = dept

                lines.append(CanonicalLine(
                    line_no=line_no,
                    line_type=LineType.ITEM,
                    item_code=l_dict.get("sku"),
                    variant_code=l_dict.get("variant", "000"),
                    description=l_dict.get("text"),
                    department_code=norm_dept,
                    quantity=Decimal(str(l_dict.get("quantity", "1"))),
                    unit_price=minor_to_decimal(l_dict.get("unitPriceMinor")),
                    extended_amount=minor_to_decimal(l_dict.get("extendedMinor")),
                    tax_group=l_dict.get("taxCode"),
                    is_voided=bool(l_dict.get("voided", False))
                ))
            elif l_type_str == "giftcard":
                lines.append(CanonicalLine(
                    line_no=line_no,
                    line_type=LineType.GIFTCARD,
                    extended_amount=minor_to_decimal(l_dict.get("amountMinor")),
                    gift_card_action=l_dict.get("action", "load").upper(),
                    card_suffix=l_dict.get("cardSuffix")
                ))

        taxes = []
        for t_dict in tx_dict.get("taxes", []):
            taxes.append(CanonicalTax(
                tax_group=t_dict["code"],
                taxable_amount=minor_to_decimal(t_dict.get("taxableMinor")),
                tax_amount=minor_to_decimal(t_dict.get("taxMinor"))
            ))

        tenders = []
        tender_method_map = {
            "cash": TenderType.CASH,
            "card": TenderType.CARD,
            "mobile": TenderType.MOBILE,
            "gift": TenderType.GIFT,
            "account": TenderType.ACCOUNT
        }

        for p_dict in tx_dict.get("payments", []):
            method_str = p_dict["method"].lower()
            t_type = tender_method_map.get(method_str, TenderType.CASH)
            amt = minor_to_decimal(p_dict.get("amountMinor"))
            tendered = minor_to_decimal(p_dict.get("tenderedMinor")) if "tenderedMinor" in p_dict else None
            change = minor_to_decimal(p_dict.get("changeMinor")) if "changeMinor" in p_dict else None

            card_last4 = p_dict.get("panSuffix") or p_dict.get("cardSuffix")

            tenders.append(CanonicalTender(
                tender_type=t_type,
                amount=amt,
                tendered=tendered,
                change=change,
                card_type=p_dict.get("network"),
                card_last4=card_last4,
                auth_code=p_dict.get("approval"),
                wallet_type=p_dict.get("wallet"),
                account_id=p_dict.get("accountId")
            ))

        cash_drop = None
        drop_dict = tx_dict.get("drop")
        if drop_dict:
            drop_status = "CANCELLED" if drop_dict.get("cancelled") else "OK"
            cash_drop = CanonicalCashDrop(
                envelope_no=drop_dict.get("envelopeNo"),
                amount=minor_to_decimal(drop_dict.get("amountMinor")),
                status=drop_status
            )

        totals = tx_dict.get("totals", {})
        net_sales = minor_to_decimal(totals.get("netMinor"))
        tax_total = minor_to_decimal(totals.get("taxMinor"))
        gift_card_loads = minor_to_decimal(totals.get("giftCardLoadsMinor"))
        grand_total = minor_to_decimal(totals.get("grandMinor"))

        transactions.append(CanonicalTransaction(
            sequence_no=seq,
            type=tx_type,
            status=status,
            device_id=device_id,
            staff_id=staff_id,
            shift_no=shift_no,
            started_at=started_at,
            ended_at=ended_at,
            original_sequence_no=original_seq,
            lines=lines,
            taxes=taxes,
            tenders=tenders,
            cash_drop=cash_drop,
            net_sales=net_sales,
            tax_total=tax_total,
            gift_card_loads=gift_card_loads,
            grand_total=grand_total
        ))

    return CanonicalTransactionLog(
        format_version="3.0",
        store_id=store_id,
        business_date=business_date,
        batch_seq=batch_seq,
        created_at=created_at,
        record_count=record_count or len(transactions),
        transactions=transactions
    )
