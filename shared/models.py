from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class TransactionType(str, Enum):
    SALE = "SALE"
    REFUND = "REFUND"
    NO_SALE = "NO_SALE"
    CASH_DROP = "CASH_DROP"


class TransactionStatus(str, Enum):
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class LineType(str, Enum):
    ITEM = "ITEM"
    GIFTCARD = "GIFTCARD"


class TenderType(str, Enum):
    CASH = "CASH"
    CARD = "CARD"
    MOBILE = "MOBILE"
    GIFT = "GIFT"
    ACCOUNT = "ACCOUNT"


class CanonicalLine(BaseModel):
    model_config = ConfigDict(extra="ignore")

    line_no: int
    line_type: LineType = LineType.ITEM
    item_code: Optional[str] = None
    variant_code: Optional[str] = "000"
    description: Optional[str] = None
    department_code: Optional[str] = None
    quantity: Decimal = Decimal("1.000")
    unit_price: Decimal = Decimal("0.00")
    extended_amount: Decimal = Decimal("0.00")
    tax_group: Optional[str] = None
    is_voided: bool = False
    gift_card_action: Optional[str] = None
    card_suffix: Optional[str] = None


class CanonicalTax(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tax_group: str
    taxable_amount: Decimal = Decimal("0.00")
    tax_amount: Decimal = Decimal("0.00")


class CanonicalTender(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tender_type: TenderType
    amount: Decimal = Decimal("0.00")
    tendered: Optional[Decimal] = None
    change: Optional[Decimal] = None
    card_type: Optional[str] = None
    card_last4: Optional[str] = None
    auth_code: Optional[str] = None
    wallet_type: Optional[str] = None
    account_id: Optional[str] = None


class CanonicalCashDrop(BaseModel):
    model_config = ConfigDict(extra="ignore")

    envelope_no: Optional[str] = None
    amount: Decimal = Decimal("0.00")
    status: str = "OK"  # 'OK' or 'CANCELLED'


class CanonicalTransaction(BaseModel):
    model_config = ConfigDict(extra="ignore")

    sequence_no: int
    type: TransactionType
    status: TransactionStatus
    device_id: str
    staff_id: str
    shift_no: int
    started_at: datetime
    ended_at: datetime
    original_sequence_no: Optional[int] = None
    lines: List[CanonicalLine] = Field(default_factory=list)
    taxes: List[CanonicalTax] = Field(default_factory=list)
    tenders: List[CanonicalTender] = Field(default_factory=list)
    cash_drop: Optional[CanonicalCashDrop] = None
    net_sales: Decimal = Decimal("0.00")
    tax_total: Decimal = Decimal("0.00")
    gift_card_loads: Decimal = Decimal("0.00")
    grand_total: Decimal = Decimal("0.00")


class CanonicalTransactionLog(BaseModel):
    model_config = ConfigDict(extra="ignore")

    format_version: str
    store_id: str
    business_date: date
    batch_seq: int
    created_at: datetime
    record_count: int
    transactions: List[CanonicalTransaction] = Field(default_factory=list)
