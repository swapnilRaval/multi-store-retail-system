import os
import time
import shutil
from playwright.sync_api import sync_playwright

def record():
    os.makedirs("docs/videos", exist_ok=True)
    
    print("Launching Chromium with video recording enabled (1920x1080)...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            record_video_dir="docs/videos",
            record_video_size={"width": 1920, "height": 1080},
            viewport={"width": 1920, "height": 1080}
        )
        page = context.new_page()

        def set_hud(title, subtitle, badge="BRIGHTLEAF"):
            page.evaluate("""({ title, subtitle, badge }) => {
                let hud = document.getElementById('demo-hud');
                if (!hud) {
                    hud = document.createElement('div');
                    hud.id = 'demo-hud';
                    hud.style.position = 'fixed';
                    hud.style.bottom = '28px';
                    hud.style.left = '50%';
                    hud.style.transform = 'translateX(-50%)';
                    hud.style.background = 'rgba(15, 17, 23, 0.94)';
                    hud.style.backdropFilter = 'blur(12px)';
                    hud.style.border = '1px solid rgba(99, 102, 241, 0.4)';
                    hud.style.boxShadow = '0 12px 32px rgba(0, 0, 0, 0.7), 0 0 0 1px rgba(255, 255, 255, 0.08)';
                    hud.style.color = '#fff';
                    hud.style.padding = '14px 28px';
                    hud.style.borderRadius = '12px';
                    hud.style.zIndex = '999999';
                    hud.style.display = 'flex';
                    hud.style.alignItems = 'center';
                    hud.style.gap = '18px';
                    hud.style.fontFamily = 'Inter, -apple-system, BlinkMacSystemFont, sans-serif';
                    hud.style.transition = 'all 0.3s cubic-bezier(0.16, 1, 0.3, 1)';
                    hud.style.maxWidth = '90vw';
                    hud.style.pointerEvents = 'none';
                    document.body.appendChild(hud);
                }
                hud.innerHTML = `
                    <div style="background: rgba(99, 102, 241, 0.2); border: 1px solid rgba(99, 102, 241, 0.6); color: #818CF8; font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; padding: 4px 10px; border-radius: 6px; white-space: nowrap;">${badge}</div>
                    <div style="display: flex; flex-direction: column; gap: 2px;">
                        <div style="font-size: 15px; font-weight: 600; color: #F9FAFB; letter-spacing: -0.01em;">${title}</div>
                        <div style="font-size: 13px; color: #9CA3AF;">${subtitle}</div>
                    </div>
                `;
            }""", {"title": title, "subtitle": subtitle, "badge": badge})

        def smooth_scroll(target_y, steps=20):
            current_y = page.evaluate("() => window.scrollY")
            diff = target_y - current_y
            for i in range(1, steps + 1):
                page.evaluate(f"() => window.scrollTo(0, {current_y + diff * (i / steps)})")
                time.sleep(0.04)

        print("Navigating to http://localhost:5173/dashboard...")
        page.goto("http://localhost:5173/dashboard")
        page.wait_for_load_state("networkidle")
        time.sleep(1)

        # ----------------------------------------------------
        # BEAT 2: Live Operational Dashboard
        # ----------------------------------------------------
        set_hud("BEAT 2 — Real-Time Operations Dashboard", "Store BL01 (Ridgefield) • Exact Decimal Financial Metrics", "BEAT 2: LIVE OPS")
        time.sleep(3)

        smooth_scroll(300)
        time.sleep(1.5)
        set_hud("BEAT 2 — Hourly Sales & Dynamic Tenders", "Hourly sales curves & multi-tender breakdown (Cash, Card, Business Account)", "BEAT 2: TENDERS")
        time.sleep(3)

        smooth_scroll(600)
        time.sleep(1.5)
        set_hud("BEAT 2 — Operational Watch List", "Real-time loss-prevention audit trail flagging voids, refunds, and price overrides", "BEAT 2: WATCH LIST")
        time.sleep(3)

        # Try clicking a watch list row to open drawer
        try:
            row = page.locator("table tbody tr").first
            if row.is_visible():
                row.click()
                time.sleep(2.5)
                page.keyboard.press("Escape")
                time.sleep(1)
        except Exception as e:
            print("Watch list click note:", e)

        smooth_scroll(0)
        time.sleep(1)

        # ----------------------------------------------------
        # BEAT 3: Cash & Shift Reconciliation
        # ----------------------------------------------------
        print("Navigating to Reconciliation...")
        page.goto("http://localhost:5173/reconciliation")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 3 — Multi-Store Shift & EOD Reconciliation", "84 historical audits across 14 dates • 77 balanced cleanly at $0.00 variance", "BEAT 3: RECONCILIATION")
        time.sleep(3)

        smooth_scroll(250)
        time.sleep(1.5)
        set_hud("BEAT 3 — Planted Anomaly Detected: -$20 Cash Variance", "Store BL02 (2026-10-09 Shift 2): Register expected $1,240 vs actual tenders $1,220", "BEAT 3: ANOMALY ISOLATED")
        time.sleep(4)

        smooth_scroll(500)
        time.sleep(1.5)
        set_hud("BEAT 3 — EOD Gross Sales Variance: +$10 Discrepancy", "Store BL01 (2026-10-04): EOD summary gross sales $10 higher than line items", "BEAT 3: AUDIT TRAIL")
        time.sleep(3.5)

        smooth_scroll(0)
        time.sleep(1)

        # ----------------------------------------------------
        # BEAT 4: Price List & Pipeline
        # ----------------------------------------------------
        print("Navigating to Price List...")
        page.goto("http://localhost:5173/price-list")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 4 — Active Store Catalog (50 Items)", "In-store price catalogs synchronized with exact decimal margins", "BEAT 4: PRICING")
        time.sleep(3)

        # Click Bulk Price Adjustment
        try:
            bulk_btn = page.get_by_role("button", name="Bulk Price Adjustment")
            if bulk_btn.is_visible():
                bulk_btn.click()
                time.sleep(1.5)
                set_hud("BEAT 4 — Bulk Price Rule Simulation", "Atomic preview of department markup (+5% with .99 rounding) before commit", "BEAT 4: RULE ENGINE")
                time.sleep(3)
                page.keyboard.press("Escape")
                time.sleep(1)
        except Exception as e:
            print("Bulk modal note:", e)

        print("Navigating to Pipeline...")
        page.goto("http://localhost:5173/pipeline")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 4 — Bi-Directional Price Sync State Machine", "Atomic .tmp write to hub inbox • ACK/REJ resolution & live revision resending", "BEAT 4: STATE MACHINE")
        time.sleep(3.5)

        # ----------------------------------------------------
        # BEAT 5: AI Feature 5A — Invoice Capture
        # ----------------------------------------------------
        print("Navigating to Invoices...")
        page.goto("http://localhost:5173/invoices")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 5 — AI Feature 5A: Multi-Modal Invoice Capture", "Processing text PDFs, scans, and delivery photos with Claude 3.5 Sonnet", "BEAT 5: VISION OCR")
        time.sleep(3)

        # Trigger extraction
        try:
            extract_btn = page.get_by_role("button", name="Extract & Analyze Invoice")
            if extract_btn.is_visible():
                extract_btn.click()
                set_hud("BEAT 5 — Claude Vision Extraction & Zero-LLM Math", "Validating line totals, case arithmetic, and deposit fees in Python Decimal", "BEAT 5: ZERO-LLM MATH")
                time.sleep(4)
                smooth_scroll(350)
                time.sleep(2)
                set_hud("BEAT 5 — Catalog Fuzzy Matching & Margin Suggestion", "Recommending target retail price to preserve 35% gross margin after cost update", "BEAT 5: MARGIN PRESERVATION")
                time.sleep(3.5)
        except Exception as e:
            print("Invoice extract note:", e)

        smooth_scroll(0)
        time.sleep(1)

        # ----------------------------------------------------
        # BEAT 6: AI Feature 5B — Ask Your Stores
        # ----------------------------------------------------
        print("Navigating to Ask Your Stores...")
        page.goto("http://localhost:5173/ask-stores")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 6 — AI Feature 5B: Natural Language Analytics", "Zero-LLM SQL: Claude selects and parameterizes from 8 pre-compiled query tools", "BEAT 6: ASK STORES")
        time.sleep(3)

        # Enter question
        try:
            input_box = page.locator("input[placeholder*='Ask a question'], textarea[placeholder*='Ask a question']").first
            if input_box.is_visible():
                input_box.fill("Compare produce department sales between Ridgefield and Downtown for the last two weeks")
                time.sleep(1)
                send_btn = page.locator("button[type='submit'], button:has-text('Send')").first
                if send_btn.is_visible():
                    send_btn.click()
                    set_hud("BEAT 6 — Visible Tool Call & Parameter Verification", "Executing query_sales_comparison with validated date ranges (zero raw SQL)", "BEAT 6: TOOL DISPATCH")
                    time.sleep(4)
                    smooth_scroll(300)
                    time.sleep(3)
        except Exception as e:
            print("Ask stores note:", e)

        # ----------------------------------------------------
        # BEAT 7: Summary & Wrap-up
        # ----------------------------------------------------
        print("Returning to Dashboard for wrap-up...")
        page.goto("http://localhost:5173/dashboard")
        page.wait_for_load_state("networkidle")
        time.sleep(1)
        set_hud("BEAT 7 — Brightleaf Multi-Store Operations Platform", "Docker Compose 1-command startup • 40/40 passing tests • Zero financial hallucinations", "BEAT 7: VERIFIED")
        time.sleep(4)

        print("Closing context and saving video...")
        context.close()
        video = page.video
        video_path = video.path() if video else None
        browser.close()

    print("Raw video path:", video_path)
    if video_path and os.path.exists(video_path):
        target_path = os.path.abspath("docs/demo_walkthrough.webm")
        shutil.copy(video_path, target_path)
        print(f"SUCCESS: Demo walkthrough video saved to {target_path}")
        return target_path
    else:
        # Search docs/videos for any webm
        files = [os.path.join("docs/videos", f) for f in os.listdir("docs/videos") if f.endswith(".webm")]
        if files:
            target_path = os.path.abspath("docs/demo_walkthrough.webm")
            shutil.copy(files[-1], target_path)
            print(f"SUCCESS: Found video and copied to {target_path}")
            return target_path
    return None

if __name__ == "__main__":
    record()
