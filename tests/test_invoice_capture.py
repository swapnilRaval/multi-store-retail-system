import os
import uuid
import pytest
from decimal import Decimal
from datetime import date
from platform.db.session import SessionLocal
from platform.ai.invoice_capture import InvoiceCaptureService, OFFLINE_INVOICE_GROUND_TRUTH
from platform.api.schemas import ConfirmInvoiceRequest, ConfirmInvoiceLineInput


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_all_six_invoices_extracted_and_validated(db):
    service = InvoiceCaptureService(db)
    invoice_files = [
        "CascadeBeverage_CBC-55190.pdf",
        "PacificSnack_PSD-883201.pdf",
        "HarborCoffee_HCR-24117.pdf",
        "SunriseBakery_SBW-1029.pdf",
        "ValleyFreshDairy_VFD-7741.jpg",
        "GreenlineSupply_GHS-30418.jpg",
    ]

    for fname in invoice_files:
        path = os.path.join("data_package", "invoices", fname)
        assert os.path.exists(path), f"Invoice file missing: {path}"

        extracted = service.extract_invoice(path)
        assert extracted.supplier_name, f"Missing supplier name in {fname}"
        assert extracted.invoice_number, f"Missing invoice number in {fname}"
        assert len(extracted.lines) > 0, f"No lines extracted for {fname}"

        validated = service.validate_and_match(extracted, target_store_id="BL01")
        assert len(validated.lines) == len(extracted.lines)
        assert validated.computed_total > 0


def test_cascade_beverage_deposit_fee_and_mismatch(db):
    """
    Cascade Beverage has a $24 container deposit fee.
    Sum of lines is $309.60 + $24.00 fee = $333.60.
    Invoice printed total is $343.60 ($10 difference).
    Our Python Decimal validator must detect this mismatch.
    """
    service = InvoiceCaptureService(db)
    extracted = service.extract_invoice("data_package/invoices/CascadeBeverage_CBC-55190.pdf")
    assert extracted.fees == Decimal("24.00")
    validated = service.validate_and_match(extracted, "BL01")

    assert validated.fees == Decimal("24.00")
    assert validated.computed_subtotal == Decimal("309.60")
    assert validated.computed_total == Decimal("333.60")
    assert validated.total_mismatch is True
    assert any("Invoice Total mismatch" in f for f in validated.validation_flags)


def test_pacific_snack_fees_and_discounts(db):
    """
    Pacific Snack has delivery fee $4.95 and promo allowance discount $12.00.
    Subtotal: $434.80.
    Total: $434.80 + $4.95 - $12.00 = $427.75.
    Must validate mathematically with 0 total mismatch.
    """
    service = InvoiceCaptureService(db)
    extracted = service.extract_invoice("data_package/invoices/PacificSnack_PSD-883201.pdf")
    validated = service.validate_and_match(extracted, "BL02")

    assert validated.computed_subtotal == Decimal("434.80")
    assert validated.fees == Decimal("4.95")
    assert validated.discounts == Decimal("12.00")
    assert validated.computed_total == Decimal("427.75")
    assert validated.total_mismatch is False
    assert len(validated.validation_flags) == 0


def test_greenline_handwritten_quantity_discrepancy(db):
    """
    Greenline Supply has handwritten annotation crossing out line 6 (AA Batteries)
    from 4 cases to 3 cases ('3 rec'd').
    The physical received goods amount is $355.80, while invoice printed total is $381.00.
    Validator must flag line discrepancy and invoice total mismatch.
    """
    service = InvoiceCaptureService(db)
    extracted = service.extract_invoice("data_package/invoices/GreenlineSupply_GHS-30418.jpg")
    validated = service.validate_and_match(extracted, "BL01")

    battery_line = next(l for l in validated.lines if "Batteries" in l.description)
    assert battery_line.quantity_cases == Decimal("3")
    assert battery_line.case_cost == Decimal("25.20")
    assert battery_line.computed_line_total == Decimal("75.60")
    assert battery_line.extracted_line_total == Decimal("100.80")
    assert battery_line.line_total_mismatch is True

    assert validated.total_mismatch is True
    assert any("CRITICAL: Physical received amount differs" in f for f in validated.validation_flags)


def test_fuzzy_matching_on_invoices_without_codes(db):
    """
    Valley Fresh Dairy and Sunrise Bakery do not have printed item codes.
    They must be matched to existing catalog items using RapidFuzz.
    """
    service = InvoiceCaptureService(db)

    # Valley Fresh Dairy
    extracted_vfd = service.extract_invoice("data_package/invoices/ValleyFreshDairy_VFD-7741.jpg")
    validated_vfd = service.validate_and_match(extracted_vfd, "BL02")

    matched_codes = [l.matched_item_code for l in validated_vfd.lines if l.matched_item_code]
    assert len(matched_codes) >= 6, "At least 6 of 8 dairy items should match catalog"
    assert "070420000645" in matched_codes or "070420000652" in matched_codes  # Whole/2% Milk

    # Sunrise Bakery
    extracted_sbw = service.extract_invoice("data_package/invoices/SunriseBakery_SBW-1029.pdf")
    validated_sbw = service.validate_and_match(extracted_sbw, "BL02")

    bakery_matches = [l.matched_item_code for l in validated_sbw.lines if l.matched_item_code]
    assert len(bakery_matches) >= 6, "At least 6 of 9 bakery items should match catalog"


def test_margin_and_pricing_suggestions(db):
    """
    Verifies that pricing suggestions compute correct margins and round to standard retail endings (.99).
    """
    service = InvoiceCaptureService(db)
    extracted = service.extract_invoice("data_package/invoices/PacificSnack_PSD-883201.pdf")
    validated = service.validate_and_match(extracted, "BL01")

    suggestions = service.calculate_margin_suggestions(validated, target_margin_pct=Decimal("40.0"))
    assert len(suggestions) > 0

    for s in suggestions:
        assert s.unit_cost > Decimal("0.00")
        assert s.suggested_price > s.unit_cost
        assert s.suggested_margin_pct >= Decimal("35.0")
        # Standard retail ending ends in .99
        assert str(s.suggested_price).endswith(".99")


def test_confirm_invoice_persistence(db):
    """
    Tests saving a confirmed invoice to PostgreSQL purchases and purchase_lines tables.
    """
    service = InvoiceCaptureService(db)
    unique_no = f"TEST-INV-{uuid.uuid4().hex[:10]}"
    req = ConfirmInvoiceRequest(
        supplier_name="Test Wholesale Co.",
        invoice_number=unique_no,
        invoice_date=date(2026, 10, 15),
        store_id="BL01",
        subtotal=Decimal("150.00"),
        fees=Decimal("5.00"),
        discounts=Decimal("0.00"),
        total_amount=Decimal("155.00"),
        validation_flags=["Test Verified"],
        lines=[
            ConfirmInvoiceLineInput(
                raw_item_code="049000000443",
                description="Cola 20oz",
                quantity_cases=Decimal("2"),
                units_per_case=24,
                case_cost=Decimal("30.00"),
                unit_cost=Decimal("1.25"),
                line_total=Decimal("60.00"),
                matched_item_code="049000000443",
                match_confidence=Decimal("1.00"),
                match_type="EXACT_CODE",
            )
        ]
    )

    purchase = service.save_purchase(req)
    assert purchase.id is not None
    assert purchase.supplier_name == "Test Wholesale Co."
    assert len(purchase.lines) == 1
    assert purchase.lines[0].matched_item_code == "049000000443"
