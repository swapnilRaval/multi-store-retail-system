from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, field_serializer


def format_decimal_2(val: Optional[Decimal]) -> str:
    if val is None:
        return "0.00"
    return f"{Decimal(val):.2f}"


def format_decimal_3(val: Optional[Decimal]) -> str:
    if val is None:
        return "0.000"
    return f"{Decimal(val):.3f}"


class StoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    store_id: str
    name: str
    city: Optional[str] = None
    state: Optional[str] = None
    timezone: str


class HeadlineFiguresResponse(BaseModel):
    store_id: str
    business_date: date
    total_sales: str
    counter_sales: str
    self_checkout_sales: str
    transaction_count: int
    average_basket: str
    gift_card_loads: str
    flagged_count: int
    last_updated: datetime


class HourlySalesPoint(BaseModel):
    hour: str
    sales: str
    transaction_count: int


class TenderBreakdownItem(BaseModel):
    tender_type: str
    total_amount: str
    transaction_count: int
    percentage: str


class DepartmentBreakdownItem(BaseModel):
    department_code: str
    department_name: str
    quantity: str
    sales: str
    percentage: str


class WatchListItem(BaseModel):
    id: int
    sequence_no: int
    business_date: date
    type: str
    status: str
    device_id: str
    staff_id: str
    timestamp: datetime
    amount: str
    watch_reasons: List[str]
    is_flagged: bool
    flag_reason: Optional[str] = None


class WatchListResponse(BaseModel):
    items: List[WatchListItem]
    total: int
    page: int
    limit: int
    pages: int


class TransactionLineDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    line_no: int
    line_type: str
    item_code: Optional[str] = None
    variant_code: Optional[str] = None
    description: Optional[str] = None
    department_code: Optional[str] = None
    quantity: str
    unit_price: str
    extended_amount: str
    tax_group: Optional[str] = None
    is_voided: bool
    is_flagged: bool
    flag_reason: Optional[str] = None


class TransactionTenderDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tender_type: str
    amount: str
    tendered: Optional[str] = None
    change: Optional[str] = None
    card_type: Optional[str] = None
    card_last4: Optional[str] = None
    wallet_type: Optional[str] = None
    account_id: Optional[str] = None


class TransactionTaxDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tax_group: str
    taxable_amount: str
    tax_amount: str


class TransactionDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: str
    sequence_no: int
    business_date: date
    batch_seq: int
    type: str
    status: str
    device_id: str
    device_type: Optional[str] = None
    staff_id: str
    staff_name: Optional[str] = None
    shift_no: int
    started_at: datetime
    ended_at: datetime
    original_sequence_no: Optional[int] = None
    net_sales: str
    tax_total: str
    gift_card_loads: str
    grand_total: str
    is_flagged_for_review: bool
    flag_reason: Optional[str] = None
    lines: List[TransactionLineDetail]
    tenders: List[TransactionTenderDetail]
    taxes: List[TransactionTaxDetail]


class TransactionSummaryItem(BaseModel):
    id: int
    store_id: str
    sequence_no: int
    business_date: date
    type: str
    status: str
    device_id: str
    staff_id: str
    started_at: datetime
    net_sales: str
    grand_total: str
    is_flagged_for_review: bool
    flag_reason: Optional[str] = None


class TransactionSearchResponse(BaseModel):
    items: List[TransactionSummaryItem]
    total: int
    page: int
    limit: int
    pages: int


class LatestStoreDateResponse(BaseModel):
    store_id: str
    business_date: date


# --- Phase 5: Price List & Pipeline Schemas ---

class ItemListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_code: str
    variant_code: str
    description: Optional[str] = None
    department_code: Optional[str] = None
    department_name: Optional[str] = None
    price: str
    pending_price: Optional[str] = None
    pending_change_id: Optional[str] = None
    tax_group: Optional[str] = None
    min_age: Optional[int] = 0
    unit: Optional[str] = "EA"
    containers: Optional[int] = 1
    active: bool = True
    is_known_master: bool = False


class PriceListResponse(BaseModel):
    items: List[ItemListItem]
    total: int
    page: int
    limit: int
    pages: int


class BulkPriceRulePreviewRequest(BaseModel):
    store_id: str
    department_code: Optional[str] = None
    rule_type: str  # PERCENTAGE or FIXED
    delta: Decimal
    rounding_rule: str = "NONE"  # NONE, NEAREST_99, NEAREST_49, NEAREST_95, ROUND_CENTS


class BulkPriceChangePreviewItem(BaseModel):
    item_code: str
    variant_code: str
    description: str
    department_code: str
    old_price: str
    new_price: str
    delta: str


class BulkPriceRulePreviewResponse(BaseModel):
    items: List[BulkPriceChangePreviewItem]
    total_affected: int


class PriceChangeItemInput(BaseModel):
    action: str = "update"  # update, add, deactivate
    code: str
    variant: str = "000"
    description: Optional[str] = None
    dept: Optional[str] = None
    price: Optional[Decimal] = None
    tax_group: Optional[str] = None
    min_age: Optional[int] = 0
    unit: Optional[str] = "EA"
    containers: Optional[int] = 1


class SubmitPriceChangeRequest(BaseModel):
    store_id: str
    items: List[PriceChangeItemInput]
    change_id: Optional[str] = None


class FixAndResendPriceChangeRequest(BaseModel):
    items: List[PriceChangeItemInput]


class PriceChangeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    change_id: str
    store_id: str
    status: str
    sent_file_path: Optional[str] = None
    raw_xml: Optional[str] = None
    payload: Optional[list] = None
    error_code: Optional[str] = None
    rejection_reason: Optional[str] = None
    parent_change_id: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


class PriceChangesListResponse(BaseModel):
    items: List[PriceChangeResponse]
    total: int
    page: int
    limit: int
    pages: int


# --- Business Accounts Schemas ---

class BusinessAccountItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: str
    business_name: str
    home_store: Optional[str] = None
    credit_limit: str
    terms: str
    status: str
    current_balance: str
    available_credit: str


class BusinessAccountChargeItem(BaseModel):
    transaction_id: int
    business_date: date
    sequence_no: int
    device_id: str
    store_id: str
    amount: str


class BusinessAccountStatementResponse(BaseModel):
    account_id: str
    business_name: str
    home_store: Optional[str] = None
    credit_limit: str
    terms: str
    status: str
    year: int
    month: int
    opening_balance: str
    total_charges: str
    total_payments: str
    closing_balance: str
    available_credit: str
    charges: List[BusinessAccountChargeItem]


# --- Phase 6: AI Features Schemas ---

class ExtractedInvoiceLine(BaseModel):
    item_code: Optional[str] = None
    description: str
    cases: Decimal
    units_per_case: int = 1
    case_cost: Decimal
    line_total: Decimal
    unit_cost: Optional[Decimal] = None


class ExtractedInvoice(BaseModel):
    supplier_name: str
    invoice_number: str
    invoice_date: str  # YYYY-MM-DD or MM/DD/YYYY
    due_date: Optional[str] = None
    terms: Optional[str] = None
    po_number: Optional[str] = None
    bill_to_store: Optional[str] = None
    lines: List[ExtractedInvoiceLine]
    subtotal: Decimal
    fees: Decimal = Decimal("0.00")
    discounts: Decimal = Decimal("0.00")
    total_due: Decimal


class CandidateMatch(BaseModel):
    item_code: str
    variant_code: str
    description: str
    department_code: str
    price: Decimal
    confidence_score: Decimal


class ValidatedInvoiceLine(BaseModel):
    line_number: int
    raw_item_code: Optional[str] = None
    description: str
    quantity_cases: Decimal
    units_per_case: int
    case_cost: Decimal
    extracted_unit_cost: Optional[Decimal] = None
    computed_unit_cost: Decimal
    extracted_line_total: Optional[Decimal] = None
    computed_line_total: Decimal
    line_total_mismatch: bool
    unit_cost_mismatch: bool
    matched_item_code: Optional[str] = None
    matched_variant_code: Optional[str] = None
    matched_description: Optional[str] = None
    current_retail_price: Optional[Decimal] = None
    current_margin_pct: Optional[Decimal] = None
    match_confidence: Decimal
    match_type: str  # 'EXACT_CODE', 'FUZZY_DESC', 'NEW_ITEM', 'UNMATCHED_SUPPLY'
    candidate_matches: List[CandidateMatch] = []
    validation_flags: List[str] = []


class ValidatedInvoice(BaseModel):
    supplier_name: str
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    terms: Optional[str] = None
    po_number: Optional[str] = None
    store_id: Optional[str] = None
    extracted_subtotal: Optional[Decimal] = None
    computed_subtotal: Decimal
    fees: Decimal
    discounts: Decimal
    extracted_total: Optional[Decimal] = None
    computed_total: Decimal
    subtotal_mismatch: bool
    total_mismatch: bool
    validation_flags: List[str] = []
    lines: List[ValidatedInvoiceLine]


class PricingSuggestion(BaseModel):
    item_code: str
    variant_code: str
    description: str
    department_code: Optional[str] = None
    unit_cost: Decimal
    current_price: Decimal
    current_margin_pct: Decimal
    target_margin_pct: Decimal
    suggested_price: Decimal
    suggested_margin_pct: Decimal
    price_change_amount: Decimal


class ConfirmInvoiceLineInput(BaseModel):
    raw_item_code: Optional[str] = None
    description: str
    quantity_cases: Decimal
    units_per_case: int = 1
    case_cost: Decimal
    unit_cost: Decimal
    line_total: Decimal
    matched_item_code: Optional[str] = None
    matched_variant_code: Optional[str] = None
    match_confidence: Optional[Decimal] = None
    match_type: Optional[str] = None
    validation_notes: Optional[str] = None


class ConfirmInvoiceRequest(BaseModel):
    supplier_name: str
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    terms: Optional[str] = None
    po_number: Optional[str] = None
    store_id: Optional[str] = None
    file_path: Optional[str] = None
    subtotal: Decimal
    fees: Decimal = Decimal("0.00")
    discounts: Decimal = Decimal("0.00")
    total_amount: Decimal
    validation_flags: List[str] = []
    lines: List[ConfirmInvoiceLineInput]


class PurchaseLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    raw_item_code: Optional[str] = None
    description: str
    quantity_cases: Decimal
    units_per_case: int
    case_cost: Decimal
    unit_cost: Decimal
    line_total: Decimal
    matched_item_code: Optional[str] = None
    matched_variant_code: Optional[str] = None
    match_confidence: Optional[Decimal] = None
    match_type: Optional[str] = None
    validation_notes: Optional[str] = None


class PurchaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_name: str
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    terms: Optional[str] = None
    po_number: Optional[str] = None
    store_id: Optional[str] = None
    subtotal: Decimal
    fees: Decimal
    discounts: Decimal
    total_amount: Decimal
    file_path: Optional[str] = None
    validation_flags: Optional[list] = None
    created_at: datetime
    lines: List[PurchaseLineResponse] = []


class AskStoresRequest(BaseModel):
    question: str
    store_id: Optional[str] = None


class AskStoresResponse(BaseModel):
    question: str
    answer: str
    tool_called: Optional[str] = None
    parameters: Optional[dict] = None
    result_table: Optional[List[dict]] = None
    columns: Optional[List[str]] = None
    is_unanswerable: bool = False


