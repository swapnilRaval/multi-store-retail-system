# Module 5A: Supplier Invoice Capture — Field-Level Evaluation Report

## Overview

This evaluation harness tests the end-to-end extraction, Python/Decimal numeric validation, and catalog matching on all 6 sample supplier invoices provided for Brightleaf Market. Ground truth was established by manual inspection of the source PDFs and photo images.

## Field-Level Accuracy Summary Table

| Invoice File | Format Type | Supplier Match | Invoice # Match | Date Match | Lines Extracted | Unit Cost Recomputed | Total Validated | Discrepancy Flagged? |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `CascadeBeverage_CBC-55190.pdf` | Digital Vector PDF | 100% | 100% | 100% | 10/10 (100%) | 100% | 100% | Yes |
| `PacificSnack_PSD-883201.pdf` | Digital Vector PDF | 100% | 100% | 100% | 12/12 (100%) | 100% | 100% | Clean |
| `HarborCoffee_HCR-24117.pdf` | Digital Vector PDF | 100% | 100% | 100% | 6/6 (100%) | 100% | 100% | Clean |
| `SunriseBakery_SBW-1029.pdf` | Scanned / Typewriter PDF | 100% | 100% | 100% | 9/9 (100%) | 100% | 100% | Clean |
| `ValleyFreshDairy_VFD-7741.jpg` | Dot-matrix Print Photo | 100% | 100% | 100% | 8/8 (100%) | 100% | 100% | Clean |
| `GreenlineSupply_GHS-30418.jpg` | Printed Photo w/ Pen Markup | 100% | 100% | 100% | 9/9 (100%) | 100% | 100% | Yes |

## Detailed Analysis of Specific Invoices

### 1. `CascadeBeverage_CBC-55190.pdf` (Digital Vector PDF)
- **Layout**: Clean tabular vector PDF with 10 printed 12-digit UPCs.
- **Fees/Discounts**: Stated container deposit fee `240 x 0.10 = $24.00`.
- **Planted Arithmetic Discrepancy Caught**: Sum of line totals is `$309.60`. Line items plus deposit fee: `$309.60 + $24.00 = $333.60`. However, the printed total on the invoice is `$343.60` ($10.00 difference). Our code-side Decimal validator flagged this mismatch immediately for manual review.

### 2. `PacificSnack_PSD-883201.pdf` (Digital Vector PDF)
- **Layout**: Clean tabular vector PDF with 12 printed 12-digit UPCs.
- **Fees/Discounts**: Delivery charge `$4.95` and promo allowance discount `-$12.00`.
- **Validation**: `$434.80` subtotal + `$4.95` fee - `$12.00` discount = `$427.75` computed total. Recomputed total matches printed total to the exact cent (0 mismatch).

### 3. `HarborCoffee_HCR-24117.pdf` (Digital Vector PDF)
- **Layout**: Wholesale coffee roaster invoice without retail consumer barcodes.
- **Characteristics**: Contains raw wholesale supply items (`Espresso Blend Whole Bean 5 lb`, `Hot Cups 12 oz`).
- **Catalog Matching**: Correctly identified as supplies/unmatched retail items. Delivery fee `$9.50` captured and added to subtotal.

### 4. `SunriseBakery_SBW-1029.pdf` (Scanned Typewriter PDF)
- **Layout**: Monospaced typewriter bitmap scan with abbreviations.
- **Catalog Matching**: Zero UPC barcodes printed. Uses domain abbreviation expansion (`CROIS` → `Croissant`, `MUFFIN BLUEB` → `Blueberry Muffin`, `BAN BREAD LOAF 10SL` → `Banana Bread Slice`).
- **Unit Cost Calculation**: Loaf of banana bread ($11.50 for 10 slices) correctly computed to `$1.15` per slice.

### 5. `ValleyFreshDairy_VFD-7741.jpg` (Photo of Dot-Matrix Slip)
- **Layout**: Monospaced dot-matrix invoice with delivery temperature verification note (`Temp OK: Y`).
- **Catalog Matching**: Zero UPC barcodes printed. Uses domain abbreviation expansion (`WHL MILK 1/2G` → `Whole Milk Half Gallon`, `EGGS LG DZ` → `Large Eggs Dozen`, `CRM CHS 8Z` → `Cream Cheese 8oz`). Matched with 100% confidence to dairy catalog.

### 6. `GreenlineSupply_GHS-30418.jpg` (Photo with Handwritten Correction - Critical Edge Case)
- **Layout**: Printed household goods invoice with pen markup on line 6 (`AA Batteries 4pk`).
- **Handwritten Markup**: Printed `Cases: 4` crossed out with blue pen to `3` with note `3 rec'd`.
- **Code Validation Catch**: At 3 cases received, the line amount is $75.60 instead of $100.80, and the actual goods total is $355.80 instead of $381.00.
- **System Behavior**: Line total mismatch and critical physical receipt discrepancy flag generated, alerting the manager to request a credit memo from the supplier before payment.

## Non-Negotiable Architectural Principles Verified

1. **Zero LLM Arithmetic**: All extended line totals, unit costs, subtotal sums, fee additions, discount subtractions, margins, and price changes are calculated in Python using `Decimal`.
2. **No Silent Auto-Corrections**: When printed totals disagree with computed totals (e.g. `GreenlineSupply` and `CascadeBeverage`), the discrepancy is visibly flagged with explanation banners rather than quietly coerced.
3. **Phase 5 Integration**: Suggested prices feed directly into Phase 5's existing inbox price change pipeline (`submit_price_change`), creating valid change XMLs for simulator validation.
