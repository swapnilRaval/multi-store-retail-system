import os
import hashlib
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Dict, Set, Tuple

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from platform.db.session import SessionLocal
from platform.db.models import (
    ProcessedFile, ImportLog, QuarantinedFile,
    Store, Device, Staff, BusinessAccount, Department, Item,
    Transaction, TransactionLine, TransactionTax, Tender, CashDrop,
    ShiftSummary, EodSummary, PriceChange
)
from platform.worker.parsers import parse_v2_xml, parse_v3_json
from shared.models import CanonicalTransactionLog


def compute_file_hash(file_path: str) -> str:
    """Computes SHA-256 hash of a file's raw content."""
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self._refresh_caches()

    def _refresh_caches(self):
        """Loads master reference keys into memory sets for fast O(1) lookups."""
        self.known_stores: Set[str] = {
            s.store_id for s in self.db.query(Store.store_id).all()
        }
        self.known_devices: Set[Tuple[str, str]] = {
            (d.store_id, d.device_id) for d in self.db.query(Device.store_id, Device.device_id).filter_by(is_known_master=True).all()
        }
        self.known_staff: Set[Tuple[str, str]] = {
            (s.store_id, s.staff_id) for s in self.db.query(Staff.store_id, Staff.staff_id).filter_by(is_known_master=True).all()
        }
        self.known_accounts: Set[str] = {
            a.account_id for a in self.db.query(BusinessAccount.account_id).filter_by(is_known_master=True).all()
        }
        self.known_departments: Set[str] = {
            d.code for d in self.db.query(Department.code).filter_by(is_known_master=True).all()
        }
        self.known_items: Set[Tuple[str, str]] = {
            (i.item_code, i.variant_code) for i in self.db.query(Item.item_code, Item.variant_code).filter_by(is_known_master=True).all()
        }

    def process_file(self, file_path: str) -> Optional[ImportLog]:
        """
        Processes an individual file from outbox.
        Idempotent, non-mutating, handles deduplication, quarantine, and unknown references.
        """
        file_name = os.path.basename(file_path)
        if file_name.endswith(".tmp") or not os.path.isfile(file_path):
            return None

        # Level 1 Dedup: Content Hash
        try:
            content_hash = compute_file_hash(file_path)
            file_size = os.path.getsize(file_path)
        except Exception as e:
            self._quarantine(file_path, file_name, None, "HASHING", f"Failed reading file: {e}")
            return None

        existing_file = self.db.query(ProcessedFile).filter_by(content_hash=content_hash).first()
        if existing_file:
            # File already processed. Do not reprocess.
            return None

        existing_quarantine = self.db.query(QuarantinedFile).filter_by(content_hash=content_hash).first()
        if existing_quarantine:
            # File already quarantined. Do not reprocess or spam quarantine table.
            return None

        # Read content
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            self._quarantine(file_path, file_name, content_hash, "READING", f"File encoding/read error: {e}")
            return None

        # Dispatch based on filename pattern
        if file_name.startswith("TLOG_"):
            return self._process_tlog(file_path, file_name, content, content_hash, file_size)
        elif file_name.startswith("SHIFT_"):
            return self._process_shift(file_path, file_name, content, content_hash, file_size)
        elif file_name.startswith("EOD_"):
            return self._process_eod(file_path, file_name, content, content_hash, file_size)
        elif file_name.startswith("PRICELIST_") or file_name.startswith("ACK_") or file_name.startswith("REJ_"):
            return self._process_auxiliary(file_path, file_name, content_hash, file_size)

        return None

    def _quarantine(self, file_path: str, file_name: str, content_hash: Optional[str], stage: str, reason: str, raw_snippet: Optional[str] = None):
        """Records damaged/unparseable file into quarantined_files without stopping pipeline."""
        try:
            if content_hash:
                existing_q = self.db.query(QuarantinedFile).filter_by(content_hash=content_hash).first()
                if existing_q:
                    return
            else:
                existing_q = self.db.query(QuarantinedFile).filter_by(file_name=file_name).first()
                if existing_q:
                    return

            q = QuarantinedFile(
                file_path=file_path,
                file_name=file_name,
                content_hash=content_hash,
                error_stage=stage,
                reason=reason,
                raw_snippet=raw_snippet[:500] if raw_snippet else None
            )
            self.db.add(q)
            self.db.commit()
            print(f"[QUARANTINE] File {file_name} quarantined: {reason}")
        except Exception as e:
            self.db.rollback()
            print(f"[ERROR] Failed to record quarantine for {file_name}: {e}")

    def _process_tlog(self, file_path: str, file_name: str, content: str, content_hash: str, file_size: int) -> Optional[ImportLog]:
        start_time = datetime.now(timezone.utc)
        format_version = "XML_V2" if file_name.endswith(".xml") else "JSON_V3"

        # Parse file into unified Canonical model
        try:
            if format_version == "XML_V2":
                canonical_log: CanonicalTransactionLog = parse_v2_xml(content)
            else:
                canonical_log: CanonicalTransactionLog = parse_v3_json(content)
        except Exception as e:
            self.db.rollback()
            self._quarantine(file_path, file_name, content_hash, "PARSING", str(e), content[:500])
            return None

        records_accepted = 0
        records_duplicate = 0
        records_flagged = 0

        try:
            # 1. Record processed_file
            pf = ProcessedFile(
                file_path=file_path,
                file_name=file_name,
                content_hash=content_hash,
                file_format=format_version,
                file_type="TLOG",
                store_id=canonical_log.store_id,
                business_date=canonical_log.business_date,
                batch_seq=canonical_log.batch_seq,
                record_count=len(canonical_log.transactions),
                file_size_bytes=file_size,
                file_created_at=canonical_log.created_at
            )
            self.db.add(pf)
            self.db.flush()

            # Ensure store exists
            if canonical_log.store_id not in self.known_stores:
                st = Store(store_id=canonical_log.store_id, name=f"Store {canonical_log.store_id}")
                self.db.add(st)
                self.known_stores.add(canonical_log.store_id)
                self.db.flush()

            # 2. Process transactions with Level 2 natural key dedup: (store_id, sequence_no)
            for tx_model in canonical_log.transactions:
                existing_tx = self.db.query(Transaction.id).filter_by(
                    store_id=canonical_log.store_id,
                    sequence_no=tx_model.sequence_no
                ).first()

                if existing_tx:
                    records_duplicate += 1
                    continue

                tx_flagged = False
                flag_reasons = []

                # Validate Device reference
                if (canonical_log.store_id, tx_model.device_id) not in self.known_devices:
                    tx_flagged = True
                    flag_reasons.append(f"Unknown device {tx_model.device_id}")
                    # Auto-insert unknown device as unconfirmed
                    if not self.db.query(Device).filter_by(store_id=canonical_log.store_id, device_id=tx_model.device_id).first():
                        dev_type = "SELF_CHECKOUT" if tx_model.device_id.startswith("K") else "COUNTER"
                        self.db.add(Device(
                            store_id=canonical_log.store_id,
                            device_id=tx_model.device_id,
                            device_type=dev_type,
                            display_name=f"Auto-discovered {tx_model.device_id}",
                            is_known_master=False
                        ))
                        self.known_devices.add((canonical_log.store_id, tx_model.device_id))

                # Validate Staff reference
                if tx_model.staff_id not in ("0", "") and (canonical_log.store_id, tx_model.staff_id) not in self.known_staff:
                    tx_flagged = True
                    flag_reasons.append(f"Unknown staff {tx_model.staff_id}")
                    if not self.db.query(Staff).filter_by(store_id=canonical_log.store_id, staff_id=tx_model.staff_id).first():
                        self.db.add(Staff(
                            store_id=canonical_log.store_id,
                            staff_id=tx_model.staff_id,
                            name=f"Staff #{tx_model.staff_id}",
                            role="Unregistered",
                            is_known_master=False
                        ))
                        self.known_staff.add((canonical_log.store_id, tx_model.staff_id))

                # Create Transaction
                tx_entity = Transaction(
                    store_id=canonical_log.store_id,
                    sequence_no=tx_model.sequence_no,
                    business_date=canonical_log.business_date,
                    batch_seq=canonical_log.batch_seq,
                    source_file_id=pf.id,
                    type=tx_model.type.value,
                    status=tx_model.status.value,
                    device_id=tx_model.device_id,
                    staff_id=tx_model.staff_id,
                    shift_no=tx_model.shift_no,
                    started_at=tx_model.started_at,
                    ended_at=tx_model.ended_at,
                    original_sequence_no=tx_model.original_sequence_no,
                    net_sales=tx_model.net_sales,
                    tax_total=tx_model.tax_total,
                    gift_card_loads=tx_model.gift_card_loads,
                    grand_total=tx_model.grand_total,
                    is_flagged_for_review=tx_flagged,
                    flag_reason="; ".join(flag_reasons) if flag_reasons else None
                )
                self.db.add(tx_entity)
                self.db.flush()

                # Lines
                for l in tx_model.lines:
                    line_flagged = False
                    line_reasons = []

                    if l.line_type.value == "ITEM":
                        if l.item_code and (l.item_code, l.variant_code or "000") not in self.known_items:
                            line_flagged = True
                            line_reasons.append(f"Unknown item {l.item_code}:{l.variant_code}")
                            # Auto-insert unknown item as unconfirmed
                            if not self.db.query(Item).filter_by(item_code=l.item_code, variant_code=l.variant_code or "000").first():
                                self.db.add(Item(
                                    item_code=l.item_code,
                                    variant_code=l.variant_code or "000",
                                    description=l.description or "Unlisted Item",
                                    department_code=l.department_code,
                                    price=l.unit_price,
                                    tax_group=l.tax_group or "T0",
                                    is_known_master=False
                                ))
                                self.known_items.add((l.item_code, l.variant_code or "000"))

                        if l.department_code and l.department_code not in self.known_departments:
                            line_flagged = True
                            line_reasons.append(f"Unknown department {l.department_code}")
                            if not self.db.query(Department).filter_by(code=l.department_code).first():
                                self.db.add(Department(
                                    code=l.department_code,
                                    name=f"Dept {l.department_code}",
                                    is_known_master=False
                                ))
                                self.known_departments.add(l.department_code)

                    line_entity = TransactionLine(
                        transaction_id=tx_entity.id,
                        line_no=l.line_no,
                        line_type=l.line_type.value,
                        item_code=l.item_code,
                        variant_code=l.variant_code,
                        description=l.description,
                        department_code=l.department_code,
                        quantity=l.quantity,
                        unit_price=l.unit_price,
                        extended_amount=l.extended_amount,
                        tax_group=l.tax_group,
                        is_voided=l.is_voided,
                        gift_card_action=l.gift_card_action,
                        card_suffix=l.card_suffix,
                        is_flagged_for_review=line_flagged,
                        flag_reason="; ".join(line_reasons) if line_reasons else None
                    )
                    self.db.add(line_entity)
                    if line_flagged:
                        tx_flagged = True

                # Taxes
                for t in tx_model.taxes:
                    self.db.add(TransactionTax(
                        transaction_id=tx_entity.id,
                        tax_group=t.tax_group,
                        taxable_amount=t.taxable_amount,
                        tax_amount=t.tax_amount
                    ))

                # Tenders
                for td in tx_model.tenders:
                    tender_flagged = False
                    tender_reasons = []

                    if td.account_id and td.account_id not in self.known_accounts:
                        tender_flagged = True
                        tender_reasons.append(f"Unknown account {td.account_id}")
                        if not self.db.query(BusinessAccount).filter_by(account_id=td.account_id).first():
                            self.db.add(BusinessAccount(
                                account_id=td.account_id,
                                business_name=f"Unknown Account {td.account_id}",
                                credit_limit=Decimal("0.00"),
                                terms="UNKNOWN",
                                status="SUSPENDED",
                                is_known_master=False
                            ))
                            self.known_accounts.add(td.account_id)

                    self.db.add(Tender(
                        transaction_id=tx_entity.id,
                        tender_type=td.tender_type.value,
                        amount=td.amount,
                        tendered=td.tendered,
                        change=td.change,
                        card_type=td.card_type,
                        card_last4=td.card_last4,
                        auth_code=td.auth_code,
                        wallet_type=td.wallet_type,
                        account_id=td.account_id,
                        is_flagged_for_review=tender_flagged,
                        flag_reason="; ".join(tender_reasons) if tender_reasons else None
                    ))
                    if tender_flagged:
                        tx_flagged = True

                # Cash drop
                if tx_model.cash_drop:
                    self.db.add(CashDrop(
                        transaction_id=tx_entity.id,
                        envelope_no=tx_model.cash_drop.envelope_no,
                        amount=tx_model.cash_drop.amount,
                        status=tx_model.cash_drop.status
                    ))

                if tx_flagged:
                    tx_entity.is_flagged_for_review = True
                    records_flagged += 1
                else:
                    records_accepted += 1

            # 3. Create ImportLog
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            log = ImportLog(
                file_id=pf.id,
                file_name=file_name,
                format_version=format_version,
                records_accepted=records_accepted,
                records_duplicate=records_duplicate,
                records_flagged=records_flagged,
                processing_duration_ms=duration_ms,
                status="SUCCESS"
            )
            self.db.add(log)
            self.db.commit()
            return log

        except Exception as e:
            self.db.rollback()
            self._quarantine(file_path, file_name, content_hash, "INGESTION", str(e))
            return None

    def _process_shift(self, file_path: str, file_name: str, content: str, content_hash: str, file_size: int) -> Optional[ImportLog]:
        try:
            if file_name.endswith(".json"):
                d = json.loads(content)
                store_id = d["store"]
                b_date = datetime.strptime(d["businessDay"], "%Y-%m-%d").date()
                shift_no = int(d["shiftNo"])
                closed_at = datetime.fromisoformat(d["closedAt"])
                opening_float = Decimal(d["cash"]["openingFloatMinor"]) / Decimal(100)
                counted_cash = Decimal(d["cash"]["countedMinor"]) / Decimal(100)
                raw_summary = d
                format_v = "JSON_V3"
            else:
                root = ET.fromstring(content)
                store_id = root.attrib["storeId"]
                b_date = datetime.strptime(root.attrib["businessDate"], "%Y-%m-%d").date()
                shift_no = int(root.attrib["shiftNo"])
                closed_at = datetime.strptime(root.attrib["closed"].strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                cash_elem = root.find("Cash")
                opening_float = Decimal(cash_elem.attrib.get("openingFloat", "0.00"))
                counted_cash = Decimal(cash_elem.attrib.get("countedCash", "0.00"))
                raw_summary = {"raw_xml": content}
                format_v = "XML_V2"

            pf = ProcessedFile(
                file_path=file_path,
                file_name=file_name,
                content_hash=content_hash,
                file_format=format_v,
                file_type="SHIFT",
                store_id=store_id,
                business_date=b_date,
                batch_seq=shift_no,
                record_count=1,
                file_size_bytes=file_size,
                file_created_at=closed_at
            )
            self.db.add(pf)
            self.db.flush()

            shift_sum = ShiftSummary(
                source_file_id=pf.id,
                store_id=store_id,
                business_date=b_date,
                shift_no=shift_no,
                closed_at=closed_at,
                opening_float=opening_float,
                counted_cash=counted_cash,
                raw_summary=raw_summary
            )
            self.db.add(shift_sum)
            from platform.reconciliation import compute_shift_reconciliation
            compute_shift_reconciliation(self.db, shift_sum)
            log = ImportLog(
                file_id=pf.id,
                file_name=file_name,
                format_version=format_v,
                records_accepted=1,
                records_duplicate=0,
                records_flagged=0,
                status="SUCCESS"
            )
            self.db.add(log)
            self.db.commit()
            return log
        except Exception as e:
            self.db.rollback()
            self._quarantine(file_path, file_name, content_hash, "SHIFT_PARSING", str(e), content[:500])
            return None

    def _process_eod(self, file_path: str, file_name: str, content: str, content_hash: str, file_size: int) -> Optional[ImportLog]:
        try:
            if file_name.endswith(".json"):
                d = json.loads(content)
                store_id = d["store"]
                b_date = datetime.strptime(d["businessDay"], "%Y-%m-%d").date()
                closed_at = datetime.fromisoformat(d["closedAt"])
                totals = d["totals"]
                tx_count = int(totals["transactions"])
                net_sales = Decimal(totals["netMinor"]) / Decimal(100)
                tax_total = Decimal(totals["taxMinor"]) / Decimal(100)
                gc_loads = Decimal(totals["giftCardLoadsMinor"]) / Decimal(100)
                grand_total = Decimal(totals["grandMinor"]) / Decimal(100)
                raw_summary = d
                format_v = "JSON_V3"
            else:
                root = ET.fromstring(content)
                store_id = root.attrib["storeId"]
                b_date = datetime.strptime(root.attrib["businessDate"], "%Y-%m-%d").date()
                closed_at = datetime.strptime(root.attrib["closed"].strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                tot_elem = root.find("Totals")
                tx_count = int(tot_elem.attrib.get("transactions", 0))
                net_sales = Decimal(tot_elem.attrib.get("netSales", "0.00"))
                tax_total = Decimal(tot_elem.attrib.get("tax", "0.00"))
                gc_loads = Decimal(tot_elem.attrib.get("giftCardLoads", "0.00"))
                grand_total = Decimal(tot_elem.attrib.get("grandTotal", "0.00"))
                raw_summary = {"raw_xml": content}
                format_v = "XML_V2"

            pf = ProcessedFile(
                file_path=file_path,
                file_name=file_name,
                content_hash=content_hash,
                file_format=format_v,
                file_type="EOD",
                store_id=store_id,
                business_date=b_date,
                batch_seq=1,
                record_count=tx_count,
                file_size_bytes=file_size,
                file_created_at=closed_at
            )
            self.db.add(pf)
            self.db.flush()

            eod_sum = EodSummary(
                source_file_id=pf.id,
                store_id=store_id,
                business_date=b_date,
                closed_at=closed_at,
                transaction_count=tx_count,
                net_sales=net_sales,
                tax_total=tax_total,
                gift_card_loads=gc_loads,
                grand_total=grand_total,
                raw_summary=raw_summary
            )
            self.db.add(eod_sum)
            from platform.reconciliation import compute_eod_reconciliation
            compute_eod_reconciliation(self.db, eod_sum)
            log = ImportLog(
                file_id=pf.id,
                file_name=file_name,
                format_version=format_v,
                records_accepted=1,
                records_duplicate=0,
                records_flagged=0,
                status="SUCCESS"
            )
            self.db.add(log)
            self.db.commit()
            return log
        except Exception as e:
            self.db.rollback()
            self._quarantine(file_path, file_name, content_hash, "EOD_PARSING", str(e), content[:500])
            return None

    def _process_auxiliary(self, file_path: str, file_name: str, content_hash: str, file_size: int) -> Optional[ImportLog]:
        try:
            parts = file_name.split("_")
            f_type = parts[0]
            store_id = parts[1].split(".")[0] if len(parts) > 1 else "UNKNOWN"
            existing_pf = self.db.query(ProcessedFile).filter_by(content_hash=content_hash).first()
            if existing_pf:
                pf = existing_pf
            else:
                pf = ProcessedFile(
                    file_path=file_path,
                    file_name=file_name,
                    content_hash=content_hash,
                    file_format="XML_V2",
                    file_type=f_type,
                    store_id=store_id,
                    file_size_bytes=file_size
                )
                self.db.add(pf)
                self.db.flush()

            # Handle ACK/REJ resolution
            if f_type in ("ACK", "REJ"):
                with open(file_path, "r", encoding="utf-8") as f:
                    xml_text = f.read()
                try:
                    root = ET.fromstring(xml_text)
                    change_id = root.attrib.get("changeId")
                    if change_id:
                        price_change = self.db.query(PriceChange).filter_by(change_id=change_id).first()
                        if price_change:
                            processed_str = root.attrib.get("processed")
                            proc_dt = datetime.strptime(processed_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc) if processed_str else datetime.now(timezone.utc)
                            price_change.resolved_at = proc_dt

                            if f_type == "ACK":
                                result = root.attrib.get("result", "APPLIED")
                                price_change.status = result
                                item_results = root.findall("ItemResult")
                                rejections = []
                                for ir in item_results:
                                    if ir.attrib.get("result") == "REJECTED":
                                        rejections.append(f"{ir.attrib.get('code')}: {ir.attrib.get('message')}")
                                    elif ir.attrib.get("result") == "APPLIED":
                                        # Apply price change to local items table
                                        code = ir.attrib.get("code")
                                        variant = ir.attrib.get("variant", "000")
                                        action = ir.attrib.get("action")
                                        if price_change.payload:
                                            for p_item in price_change.payload:
                                                if p_item.get("code") == code and p_item.get("variant", "000") == variant:
                                                    db_item = self.db.query(Item).filter_by(item_code=code, variant_code=variant).first()
                                                    if db_item:
                                                        if action == "update":
                                                            if "price" in p_item and p_item["price"] is not None:
                                                                db_item.price = Decimal(str(p_item["price"]))
                                                            if "description" in p_item and p_item["description"]:
                                                                db_item.description = str(p_item["description"])
                                                        elif action == "deactivate":
                                                            db_item.active = False
                                                    elif action == "add":
                                                        new_it = Item(
                                                            item_code=code,
                                                            variant_code=variant,
                                                            description=p_item.get("description", ""),
                                                            department_code=p_item.get("dept", "99"),
                                                            price=Decimal(p_item.get("price", "0.00")),
                                                            tax_group=p_item.get("taxGroup", "T0"),
                                                            active=True
                                                        )
                                                        self.db.add(new_it)
                                if rejections:
                                    price_change.rejection_reason = "; ".join(rejections)
                            elif f_type == "REJ":
                                price_change.status = "REJECTED"
                                price_change.error_code = root.attrib.get("errorCode")
                                price_change.rejection_reason = root.attrib.get("message")
                except Exception as ex:
                    print(f"Warning: could not parse ACK/REJ XML: {ex}")

            log = ImportLog(
                file_id=pf.id,
                file_name=file_name,
                format_version="XML_V2",
                records_accepted=1,
                status="SUCCESS"
            )
            self.db.add(log)
            self.db.commit()
            return log
        except Exception as e:
            self.db.rollback()
            self._quarantine(file_path, file_name, content_hash, "AUX_PARSING", str(e))
            return None
