import xml.etree.ElementTree as ET
from datetime import datetime, date
from decimal import Decimal
from typing import Optional
import zoneinfo

from shared.models import (
    CanonicalTransactionLog, CanonicalTransaction, CanonicalLine,
    CanonicalTax, CanonicalTender, CanonicalCashDrop,
    TransactionType, TransactionStatus, LineType, TenderType
)

PACIFIC_TZ = zoneinfo.ZoneInfo("America/Los_Angeles")


def parse_v2_datetime(dt_str: str) -> datetime:
    """Parses local date-time string e.g. '2026-10-01 07:05:17' with store timezone."""
    dt = datetime.strptime(dt_str.strip(), "%Y-%m-%d %H:%M:%S")
    return dt.replace(tzinfo=PACIFIC_TZ)


def parse_v2_xml(content: str) -> CanonicalTransactionLog:
    """Parses a v2 XML TLOG file into the unified CanonicalTransactionLog model."""
    root = ET.fromstring(content)
    if root.tag != "TransactionLog":
        raise ValueError(f"Expected root tag <TransactionLog>, found <{root.tag}>")

    store_id = root.attrib["storeId"]
    business_date = datetime.strptime(root.attrib["businessDate"], "%Y-%m-%d").date()
    batch_seq = int(root.attrib["batchSeq"])
    created_at = parse_v2_datetime(root.attrib["created"])
    record_count = int(root.attrib.get("recordCount", 0))

    transactions = []
    for tx_elem in root.findall("Transaction"):
        seq = int(tx_elem.attrib["seq"])
        tx_type_raw = tx_elem.attrib["type"].upper()
        tx_type = TransactionType(tx_type_raw)
        status_raw = tx_elem.attrib["status"].upper()
        status = TransactionStatus(status_raw)
        device_id = tx_elem.attrib["device"]
        staff_id = str(tx_elem.attrib["staff"])
        shift_no = int(tx_elem.attrib["shift"])
        started_at = parse_v2_datetime(tx_elem.attrib["start"])
        ended_at = parse_v2_datetime(tx_elem.attrib["end"])

        orig_seq_raw = tx_elem.attrib.get("originalSeq")
        original_seq = int(orig_seq_raw) if orig_seq_raw else None

        lines = []
        # 1. Item lines
        for item_elem in tx_elem.findall("ItemLine"):
            line_no = int(item_elem.attrib["line"])
            is_void = item_elem.attrib.get("status") == "VOID"
            qty = Decimal(item_elem.attrib.get("qty", "1"))
            unit_price = Decimal(item_elem.attrib.get("unitPrice", "0.00"))
            amount = Decimal(item_elem.attrib.get("amount", "0.00"))

            lines.append(CanonicalLine(
                line_no=line_no,
                line_type=LineType.ITEM,
                item_code=item_elem.attrib.get("itemCode"),
                variant_code=item_elem.attrib.get("variant", "000"),
                description=item_elem.attrib.get("desc"),
                department_code=item_elem.attrib.get("dept"),
                quantity=qty,
                unit_price=unit_price,
                extended_amount=amount,
                tax_group=item_elem.attrib.get("taxGroup"),
                is_voided=is_void
            ))

        # 2. Gift card lines
        for gc_elem in tx_elem.findall("GiftCardLine"):
            line_no = int(gc_elem.attrib["line"])
            action = gc_elem.attrib.get("action", "LOAD")
            card_last4 = gc_elem.attrib.get("cardLast4")
            amount = Decimal(gc_elem.attrib.get("amount", "0.00"))

            lines.append(CanonicalLine(
                line_no=line_no,
                line_type=LineType.GIFTCARD,
                extended_amount=amount,
                gift_card_action=action,
                card_suffix=card_last4
            ))

        # 3. Taxes
        taxes = []
        for tax_elem in tx_elem.findall("Tax"):
            group = tax_elem.attrib["group"]
            taxable = Decimal(tax_elem.attrib.get("taxable", "0.00"))
            amt = Decimal(tax_elem.attrib.get("amount", "0.00"))
            taxes.append(CanonicalTax(tax_group=group, taxable_amount=taxable, tax_amount=amt))

        # 4. Tenders
        tenders = []
        for tender_elem in tx_elem.findall("Tender"):
            t_type_raw = tender_elem.attrib["type"].upper()
            t_type = TenderType(t_type_raw)
            amt = Decimal(tender_elem.attrib.get("amount", "0.00"))

            tendered_raw = tender_elem.attrib.get("tendered")
            tendered = Decimal(tendered_raw) if tendered_raw is not None else None

            change_raw = tender_elem.attrib.get("change")
            change = Decimal(change_raw) if change_raw is not None else None

            card_last4 = tender_elem.attrib.get("last4") or tender_elem.attrib.get("cardLast4")

            tenders.append(CanonicalTender(
                tender_type=t_type,
                amount=amt,
                tendered=tendered,
                change=change,
                card_type=tender_elem.attrib.get("cardType"),
                card_last4=card_last4,
                auth_code=tender_elem.attrib.get("auth"),
                wallet_type=tender_elem.attrib.get("wallet"),
                account_id=tender_elem.attrib.get("account")
            ))

        # 5. CashDrop
        cash_drop = None
        cd_elem = tx_elem.find("CashDrop")
        if cd_elem is not None:
            envelope = cd_elem.attrib.get("envelope")
            amt = Decimal(cd_elem.attrib.get("amount", "0.00"))
            drop_status = cd_elem.attrib.get("status", "OK")
            cash_drop = CanonicalCashDrop(envelope_no=envelope, amount=amt, status=drop_status)

        # 6. Totals
        net_sales = Decimal("0.00")
        tax_total = Decimal("0.00")
        gift_card_loads = Decimal("0.00")
        grand_total = Decimal("0.00")

        total_elem = tx_elem.find("Total")
        if total_elem is not None:
            net_sales = Decimal(total_elem.attrib.get("net", "0.00"))
            tax_total = Decimal(total_elem.attrib.get("tax", "0.00"))
            gift_card_loads = Decimal(total_elem.attrib.get("giftCardLoads", "0.00"))
            grand_total = Decimal(total_elem.attrib.get("total", "0.00"))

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
        format_version="2.1",
        store_id=store_id,
        business_date=business_date,
        batch_seq=batch_seq,
        created_at=created_at,
        record_count=record_count or len(transactions),
        transactions=transactions
    )
