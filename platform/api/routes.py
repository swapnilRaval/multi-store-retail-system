from datetime import date
from decimal import Decimal
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, File, UploadFile, Body
from sqlalchemy.orm import Session

from platform.db.session import get_db
from platform.api import services
from platform.api.schemas import (
    StoreResponse, LatestStoreDateResponse,
    HeadlineFiguresResponse, HourlySalesPoint,
    TenderBreakdownItem, DepartmentBreakdownItem,
    WatchListResponse, TransactionSearchResponse, TransactionDetailResponse,
    ItemListItem, PriceListResponse,
    BulkPriceRulePreviewRequest, BulkPriceRulePreviewResponse,
    SubmitPriceChangeRequest, FixAndResendPriceChangeRequest,
    PriceChangeResponse, PriceChangesListResponse,
    BusinessAccountItem, BusinessAccountStatementResponse,
    ValidatedInvoice, PricingSuggestion, ConfirmInvoiceRequest, PurchaseResponse,
    AskStoresRequest, AskStoresResponse
)

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/stores", response_model=List[StoreResponse])
def list_stores(db: Session = Depends(get_db)):
    return services.get_all_stores(db)


@router.get("/stores/{store_id}/dates", response_model=List[date])
def list_available_dates(store_id: str, db: Session = Depends(get_db)):
    return services.get_available_dates_for_store(db, store_id)


@router.get("/dashboard/latest", response_model=Optional[LatestStoreDateResponse])
def get_latest_store_date(db: Session = Depends(get_db)):
    res = services.get_latest_store_and_date(db)
    if not res:
        raise HTTPException(status_code=404, detail="No transaction data found in database")
    return res


@router.get("/dashboard/headline", response_model=HeadlineFiguresResponse)
def get_headline(
    store_id: str = Query(..., description="Store ID, e.g. BL01"),
    business_date: date = Query(..., description="Business date, YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    return services.get_headline_figures(db, store_id, business_date)


@router.get("/dashboard/sales-by-hour", response_model=List[HourlySalesPoint])
def get_sales_by_hour(
    store_id: str = Query(...),
    business_date: date = Query(...),
    db: Session = Depends(get_db)
):
    return services.get_sales_by_hour(db, store_id, business_date)


@router.get("/dashboard/tenders", response_model=List[TenderBreakdownItem])
def get_tenders(
    store_id: str = Query(...),
    business_date: date = Query(...),
    db: Session = Depends(get_db)
):
    return services.get_tenders_breakdown(db, store_id, business_date)


@router.get("/dashboard/departments", response_model=List[DepartmentBreakdownItem])
def get_departments(
    store_id: str = Query(...),
    business_date: date = Query(...),
    db: Session = Depends(get_db)
):
    return services.get_departments_breakdown(db, store_id, business_date)


@router.get("/dashboard/watch-list", response_model=WatchListResponse)
def get_watch_list(
    store_id: str = Query(...),
    business_date: date = Query(...),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return services.get_watch_list(db, store_id, business_date, page=page, limit=limit)


@router.get("/transactions", response_model=TransactionSearchResponse)
def search_transactions(
    store_id: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    department_code: Optional[str] = Query(None),
    tender_type: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    device_id: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    is_flagged: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return services.search_transactions(
        db=db,
        store_id=store_id,
        date_from=date_from,
        date_to=date_to,
        department_code=department_code,
        tender_type=tender_type,
        event_type=event_type,
        device_id=device_id,
        staff_id=staff_id,
        is_flagged=is_flagged,
        page=page,
        limit=limit
    )


@router.get("/transactions/{transaction_id}", response_model=TransactionDetailResponse)
def get_transaction_detail(transaction_id: int, db: Session = Depends(get_db)):
    tx = services.get_transaction_detail(db, transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
    return tx


# --- Phase 5: Price List & Pipeline Routes ---

@router.get("/price-list", response_model=PriceListResponse, tags=["price-list"])
def list_price_list(
    store_id: Optional[str] = Query(None),
    department_code: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    active_only: bool = Query(False),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    return services.get_price_list(
        db=db,
        store_id=store_id,
        department_code=department_code,
        search=search,
        active_only=active_only,
        page=page,
        limit=limit
    )


@router.post("/price-changes/preview", response_model=BulkPriceRulePreviewResponse, tags=["price-changes"])
def preview_bulk_price_rule(
    req: BulkPriceRulePreviewRequest,
    db: Session = Depends(get_db)
):
    return services.preview_bulk_price_change(
        db=db,
        store_id=req.store_id,
        department_code=req.department_code,
        rule_type=req.rule_type,
        delta=req.delta,
        rounding_rule=req.rounding_rule
    )


@router.post("/price-changes", response_model=PriceChangeResponse, tags=["price-changes"])
def submit_price_change(
    req: SubmitPriceChangeRequest,
    db: Session = Depends(get_db)
):
    return services.submit_price_change(
        db=db,
        store_id=req.store_id,
        items=req.items,
        change_id=req.change_id
    )


@router.get("/price-changes", response_model=PriceChangesListResponse, tags=["price-changes"])
def list_price_changes(
    store_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return services.list_price_changes(
        db=db,
        store_id=store_id,
        page=page,
        limit=limit
    )


@router.get("/price-changes/{change_id}", response_model=PriceChangeResponse, tags=["price-changes"])
def get_price_change(
    change_id: str,
    db: Session = Depends(get_db)
):
    pc = services.get_price_change(db, change_id)
    if not pc:
        raise HTTPException(status_code=404, detail=f"Price change '{change_id}' not found")
    return pc


@router.post("/price-changes/{change_id}/resend", response_model=PriceChangeResponse, tags=["price-changes"])
def fix_and_resend_price_change(
    change_id: str,
    req: FixAndResendPriceChangeRequest,
    db: Session = Depends(get_db)
):
    return services.fix_and_resend_price_change(
        db=db,
        original_change_id=change_id,
        corrected_items=req.items
    )


# --- Phase 5: Business Accounts Routes ---

@router.get("/business-accounts", response_model=List[BusinessAccountItem], tags=["business-accounts"])
def list_business_accounts(db: Session = Depends(get_db)):
    return services.get_business_accounts(db)


@router.get("/business-accounts/{account_id}/statement", response_model=BusinessAccountStatementResponse, tags=["business-accounts"])
def get_business_account_statement(
    account_id: str,
    year: int = Query(2026, ge=2020, le=2030),
    month: int = Query(10, ge=1, le=12),
    db: Session = Depends(get_db)
):
    return services.get_business_account_statement(
        db=db,
        account_id=account_id,
        year=year,
        month=month
    )


# --- Phase 6: AI Features Routes (5A Invoice Capture + 5B Ask Stores) ---

@router.get("/invoices/samples", response_model=List[Dict[str, Any]], tags=["ai-invoices"])
def list_sample_invoices():
    """Lists the 6 supplier invoices provided in data_package/invoices."""
    import os
    inv_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data_package", "invoices"))
    if not os.path.exists(inv_dir):
        return []
    res = []
    for f in os.listdir(inv_dir):
        if f.lower().endswith((".pdf", ".jpg", ".jpeg", ".png")):
            fp = os.path.join(inv_dir, f)
            res.append({
                "file_name": f,
                "file_path": fp,
                "file_size": os.path.getsize(fp),
                "is_pdf": f.lower().endswith(".pdf"),
            })
    return res


@router.post("/invoices/extract", response_model=ValidatedInvoice, tags=["ai-invoices"])
async def extract_and_validate_invoice(
    file_path: Optional[str] = Body(None),
    store_id: Optional[str] = Body(None),
    db: Session = Depends(get_db)
):
    """
    Extracts invoice details and performs strict code-side Decimal validation and catalog matching.
    """
    from platform.ai.invoice_capture import InvoiceCaptureService
    service = InvoiceCaptureService(db)

    if not file_path:
        raise HTTPException(status_code=400, detail="file_path is required")

    import os
    if not os.path.exists(file_path):
        # Check if it's relative to data_package/invoices
        alt_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data_package", "invoices", os.path.basename(file_path)))
        if os.path.exists(alt_path):
            file_path = alt_path
        else:
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    with open(file_path, "rb") as f:
        raw_bytes = f.read()

    extracted = service.extract_invoice(file_path, raw_bytes=raw_bytes)
    validated = service.validate_and_match(extracted, target_store_id=store_id)
    return validated


@router.post("/invoices/suggest-prices", response_model=List[PricingSuggestion], tags=["ai-invoices"])
def suggest_invoice_prices(
    validated_invoice: ValidatedInvoice,
    target_margin_pct: Decimal = Body(Decimal("35.0")),
    db: Session = Depends(get_db)
):
    """
    Computes margins and suggested retail prices from an invoice.
    Price = Unit_Cost / (1 - Target_Margin), rounded with standard retail rules.
    """
    from platform.ai.invoice_capture import InvoiceCaptureService
    service = InvoiceCaptureService(db)
    return service.calculate_margin_suggestions(validated_invoice, target_margin_pct=target_margin_pct)


@router.post("/invoices/confirm", response_model=PurchaseResponse, tags=["ai-invoices"])
def confirm_and_save_invoice(
    req: ConfirmInvoiceRequest,
    db: Session = Depends(get_db)
):
    """
    Saves verified invoice as a purchase record with matched catalog items.
    """
    from platform.ai.invoice_capture import InvoiceCaptureService
    service = InvoiceCaptureService(db)
    purchase = service.save_purchase(req)
    return purchase


@router.get("/invoices", response_model=List[PurchaseResponse], tags=["ai-invoices"])
def list_purchases(db: Session = Depends(get_db)):
    """Lists all confirmed supplier invoices."""
    from platform.db.models import Purchase
    return db.query(Purchase).order_by(Purchase.created_at.desc()).all()


@router.post("/ask-stores", response_model=AskStoresResponse, tags=["ai-ask-stores"])
def ask_stores_query(
    req: AskStoresRequest,
    db: Session = Depends(get_db)
):
    """
    Natural-language store operations query interface.
    Model selects from fixed, typed tool suite. Raw SQL is strictly disallowed.
    """
    from platform.ai.ask_stores import AskStoresAgent
    agent = AskStoresAgent(db)
    return agent.answer_question(req.question, default_store_id=req.store_id)


@router.get("/ask-stores/tools", response_model=List[Dict[str, Any]], tags=["ai-ask-stores"])
def list_ask_stores_tools():
    """Lists the 8 fixed query tools available to Ask Your Stores."""
    from platform.ai.ask_stores import AVAILABLE_TOOLS_SPECS
    return AVAILABLE_TOOLS_SPECS


@router.get("/reconciliation", tags=["reconciliation"])
def get_reconciliation_summary(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    store_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    from platform.ai import store_queries
    s_date = start_date or date(2026, 10, 1)
    e_date = end_date or date(2026, 10, 14)
    return store_queries.reconciliation_status_summary(db, s_date, e_date, store_id)



