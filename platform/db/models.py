from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, BigInteger, String, Text, Numeric, Boolean, Date,
    DateTime, ForeignKey, UniqueConstraint, JSON
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ProcessedFile(Base):
    __tablename__ = "processed_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_path = Column(Text, nullable=False)
    file_name = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, unique=True, index=True)
    file_format = Column(String(10), nullable=False)  # 'XML_V2', 'JSON_V3'
    file_type = Column(String(20), nullable=False)    # 'TLOG', 'SHIFT', 'EOD', 'PRICELIST', 'ACK', 'REJ'
    store_id = Column(String(10), nullable=False, index=True)
    business_date = Column(Date, nullable=True, index=True)
    batch_seq = Column(Integer, nullable=True)
    record_count = Column(Integer, nullable=True)
    file_size_bytes = Column(BigInteger, nullable=False)
    file_created_at = Column(DateTime(timezone=True), nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    import_logs = relationship("ImportLog", back_populates="processed_file")
    transactions = relationship("Transaction", back_populates="source_file")


class ImportLog(Base):
    __tablename__ = "import_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_id = Column(Integer, ForeignKey("processed_files.id"), nullable=True)
    file_name = Column(Text, nullable=False)
    format_version = Column(String(10), nullable=False)
    records_accepted = Column(Integer, nullable=False, default=0)
    records_duplicate = Column(Integer, nullable=False, default=0)
    records_flagged = Column(Integer, nullable=False, default=0)
    processing_duration_ms = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False)  # 'SUCCESS', 'PARTIAL', 'FAILED'
    error_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    processed_file = relationship("ProcessedFile", back_populates="import_logs")


class QuarantinedFile(Base):
    __tablename__ = "quarantined_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_path = Column(Text, nullable=False)
    file_name = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)
    error_stage = Column(String(50), nullable=False)  # 'HASHING', 'PARSING', 'VALIDATION'
    reason = Column(Text, nullable=False)
    raw_snippet = Column(Text, nullable=True)
    quarantined_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class Store(Base):
    __tablename__ = "stores"

    store_id = Column(String(10), primary_key=True)
    name = Column(String(100), nullable=False)
    address = Column(Text, nullable=True)
    city = Column(String(50), nullable=True)
    state = Column(String(10), nullable=True)
    timezone = Column(String(50), nullable=False, default="America/Los_Angeles")
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class Device(Base):
    __tablename__ = "devices"

    store_id = Column(String(10), ForeignKey("stores.store_id"), primary_key=True)
    device_id = Column(String(10), primary_key=True)
    device_type = Column(String(20), nullable=False)  # 'COUNTER', 'SELF_CHECKOUT'
    display_name = Column(String(50), nullable=True)
    is_known_master = Column(Boolean, nullable=False, default=True)


class Staff(Base):
    __tablename__ = "staff"

    store_id = Column(String(10), ForeignKey("stores.store_id"), primary_key=True)
    staff_id = Column(String(10), primary_key=True)
    name = Column(String(100), nullable=False)
    role = Column(String(50), nullable=True)
    is_known_master = Column(Boolean, nullable=False, default=True)


class BusinessAccount(Base):
    __tablename__ = "business_accounts"

    account_id = Column(String(20), primary_key=True)
    business_name = Column(String(100), nullable=False)
    home_store = Column(String(10), ForeignKey("stores.store_id"), nullable=True)
    credit_limit = Column(Numeric(12, 2), nullable=False)
    terms = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False)  # 'ACTIVE', 'SUSPENDED'
    is_known_master = Column(Boolean, nullable=False, default=True)


class Department(Base):
    __tablename__ = "departments"

    code = Column(String(10), primary_key=True)  # Normalized (e.g. '10', '11', '77', '99')
    name = Column(String(50), nullable=False)
    default_tax_group = Column(String(10), nullable=True)
    min_age = Column(Integer, nullable=False, default=0)
    is_known_master = Column(Boolean, nullable=False, default=True)


class Item(Base):
    __tablename__ = "items"

    item_code = Column(String(30), primary_key=True)
    variant_code = Column(String(10), primary_key=True, default="000")
    description = Column(String(100), nullable=False)
    department_code = Column(String(10), ForeignKey("departments.code"), nullable=True)
    price = Column(Numeric(12, 2), nullable=False)
    tax_group = Column(String(10), nullable=False)  # 'T0', 'T1', 'T2'
    min_age = Column(Integer, nullable=False, default=0)
    unit = Column(String(10), nullable=False, default="EA")
    containers = Column(Integer, nullable=False, default=0)
    active = Column(Boolean, nullable=False, default=True)
    is_known_master = Column(Boolean, nullable=False, default=True)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("store_id", "sequence_no", name="uq_store_tx_sequence"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=False, index=True)
    sequence_no = Column(Integer, nullable=False, index=True)
    business_date = Column(Date, nullable=False, index=True)
    batch_seq = Column(Integer, nullable=False)
    source_file_id = Column(Integer, ForeignKey("processed_files.id"), nullable=True)
    type = Column(String(20), nullable=False)  # 'SALE', 'REFUND', 'NO_SALE', 'CASH_DROP'
    status = Column(String(20), nullable=False)  # 'COMPLETED', 'CANCELLED'
    device_id = Column(String(10), nullable=False)
    staff_id = Column(String(10), nullable=False)
    shift_no = Column(Integer, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=False)
    original_sequence_no = Column(Integer, nullable=True)
    net_sales = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    tax_total = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    gift_card_loads = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    grand_total = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    is_flagged_for_review = Column(Boolean, nullable=False, default=False)
    flag_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    source_file = relationship("ProcessedFile", back_populates="transactions")
    lines = relationship("TransactionLine", back_populates="transaction", cascade="all, delete-orphan")
    taxes = relationship("TransactionTax", back_populates="transaction", cascade="all, delete-orphan")
    tenders = relationship("Tender", back_populates="transaction", cascade="all, delete-orphan")
    cash_drops = relationship("CashDrop", back_populates="transaction", cascade="all, delete-orphan")


class TransactionLine(Base):
    __tablename__ = "transaction_lines"
    __table_args__ = (
        UniqueConstraint("transaction_id", "line_no", name="uq_tx_line"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    transaction_id = Column(BigInteger, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    line_no = Column(Integer, nullable=False)
    line_type = Column(String(20), nullable=False, default="ITEM")  # 'ITEM', 'GIFTCARD'
    item_code = Column(String(30), nullable=True)
    variant_code = Column(String(10), nullable=True)
    description = Column(String(100), nullable=True)
    department_code = Column(String(10), nullable=True)
    quantity = Column(Numeric(10, 3), nullable=False, default=Decimal("1.000"))
    unit_price = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    extended_amount = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    tax_group = Column(String(10), nullable=True)
    is_voided = Column(Boolean, nullable=False, default=False)
    gift_card_action = Column(String(20), nullable=True)
    card_suffix = Column(String(10), nullable=True)
    is_flagged_for_review = Column(Boolean, nullable=False, default=False)
    flag_reason = Column(Text, nullable=True)

    transaction = relationship("Transaction", back_populates="lines")


class TransactionTax(Base):
    __tablename__ = "transaction_taxes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    transaction_id = Column(BigInteger, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    tax_group = Column(String(10), nullable=False)
    taxable_amount = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    tax_amount = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))

    transaction = relationship("Transaction", back_populates="taxes")


class Tender(Base):
    __tablename__ = "tenders"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    transaction_id = Column(BigInteger, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    tender_type = Column(String(20), nullable=False)  # 'CASH', 'CARD', 'MOBILE', 'GIFT', 'ACCOUNT'
    amount = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    tendered = Column(Numeric(12, 2), nullable=True)
    change = Column(Numeric(12, 2), nullable=True)
    card_type = Column(String(20), nullable=True)
    card_last4 = Column(String(10), nullable=True)
    auth_code = Column(String(30), nullable=True)
    wallet_type = Column(String(30), nullable=True)
    account_id = Column(String(20), nullable=True)
    is_flagged_for_review = Column(Boolean, nullable=False, default=False)
    flag_reason = Column(Text, nullable=True)

    transaction = relationship("Transaction", back_populates="tenders")


class CashDrop(Base):
    __tablename__ = "cash_drops"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    transaction_id = Column(BigInteger, ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    envelope_no = Column(String(20), nullable=True)
    amount = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    status = Column(String(20), nullable=False, default="OK")

    transaction = relationship("Transaction", back_populates="cash_drops")


class ShiftSummary(Base):
    __tablename__ = "shift_summaries"
    __table_args__ = (
        UniqueConstraint("store_id", "business_date", "shift_no", name="uq_store_shift"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_file_id = Column(Integer, ForeignKey("processed_files.id"), nullable=True)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=False)
    business_date = Column(Date, nullable=False)
    shift_no = Column(Integer, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=False)
    opening_float = Column(Numeric(12, 2), nullable=False)
    counted_cash = Column(Numeric(12, 2), nullable=False)
    expected_cash = Column(Numeric(12, 2), nullable=True)
    cash_variance = Column(Numeric(12, 2), nullable=True)
    raw_summary = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class EodSummary(Base):
    __tablename__ = "eod_summaries"
    __table_args__ = (
        UniqueConstraint("store_id", "business_date", name="uq_store_eod"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_file_id = Column(Integer, ForeignKey("processed_files.id"), nullable=True)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=False)
    business_date = Column(Date, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=False)
    transaction_count = Column(Integer, nullable=False)
    net_sales = Column(Numeric(12, 2), nullable=False)
    tax_total = Column(Numeric(12, 2), nullable=False)
    gift_card_loads = Column(Numeric(12, 2), nullable=False)
    grand_total = Column(Numeric(12, 2), nullable=False)
    raw_summary = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class ReconciliationLog(Base):
    __tablename__ = "reconciliation_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=False)
    business_date = Column(Date, nullable=False)
    reconciliation_type = Column(String(20), nullable=False)  # 'SHIFT_CASH', 'EOD_TOTALS', 'EOD_DEPT', 'EOD_TAX'
    target_identifier = Column(String(50), nullable=True)
    hub_reported_value = Column(Numeric(12, 2), nullable=False)
    computed_value = Column(Numeric(12, 2), nullable=False)
    discrepancy_amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), nullable=False)  # 'MATCHED', 'DISCREPANCY'
    anomaly_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class PriceChange(Base):
    __tablename__ = "price_changes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    change_id = Column(String(50), nullable=False, unique=True, index=True)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="PENDING")  # 'PENDING', 'APPLIED', 'PARTIAL', 'REJECTED'
    sent_file_path = Column(Text, nullable=True)
    raw_xml = Column(Text, nullable=True)
    payload = Column(JSON, nullable=False)
    error_code = Column(String(20), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    parent_change_id = Column(String(50), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class Purchase(Base):
    __tablename__ = "purchases"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    supplier_name = Column(String(100), nullable=False)
    invoice_number = Column(String(50), nullable=False, unique=True, index=True)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=True)
    terms = Column(String(50), nullable=True)
    po_number = Column(String(50), nullable=True)
    subtotal = Column(Numeric(12, 2), nullable=False)
    fees = Column(Numeric(12, 2), nullable=False, default=0)
    discounts = Column(Numeric(12, 2), nullable=False, default=0)
    total_amount = Column(Numeric(12, 2), nullable=False)
    store_id = Column(String(10), ForeignKey("stores.store_id"), nullable=True)
    file_path = Column(String(255), nullable=True)
    raw_extraction = Column(JSON, nullable=True)
    validation_flags = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    lines = relationship("PurchaseLine", back_populates="purchase", cascade="all, delete-orphan")


class PurchaseLine(Base):
    __tablename__ = "purchase_lines"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    purchase_id = Column(BigInteger, ForeignKey("purchases.id"), nullable=False, index=True)
    raw_item_code = Column(String(50), nullable=True)
    description = Column(String(255), nullable=False)
    quantity_cases = Column(Numeric(10, 2), nullable=False)
    units_per_case = Column(Integer, nullable=False, default=1)
    case_cost = Column(Numeric(12, 2), nullable=False)
    unit_cost = Column(Numeric(12, 4), nullable=False)
    line_total = Column(Numeric(12, 2), nullable=False)
    matched_item_code = Column(String(50), nullable=True)
    matched_variant_code = Column(String(10), nullable=True)
    match_confidence = Column(Numeric(5, 2), nullable=True)
    match_type = Column(String(20), nullable=True)  # 'EXACT_CODE', 'FUZZY_DESC', 'NEW_ITEM', 'MANUAL'
    validation_notes = Column(Text, nullable=True)

    purchase = relationship("Purchase", back_populates="lines")


