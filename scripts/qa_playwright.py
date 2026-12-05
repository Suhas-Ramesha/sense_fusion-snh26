"""Playwright UI & Visual QA verification for SenseFusion Streamlit app."""

from __future__ import annotations

from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

SCREENSHOT_DIR = Path("docs/screenshots")


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto("http://localhost:8501", wait_until="networkidle")
        page.get_by_role("button", name="Run demo").wait_for(state="visible", timeout=45000)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_healthy.png"), full_page=True)

        # 1. Run demo flow
        page.get_by_role("button", name="Run demo").click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_demo.png"), full_page=True)

        # 2. Break-it flow: toggle Kill Vibration
        page.get_by_text("Kill Vibration").click()
        page.wait_for_timeout(1200)
        assert page.locator("text=INFERRED").count() >= 1, "Expected INFERRED badge when Vibration is killed"
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_breakit.png"), full_page=True)

        # 3. Proof & Calibration tab
        proof_tab = page.get_by_role("tab", name="Proof & Calibration")
        proof_tab.scroll_into_view_if_needed()
        proof_tab.click()
        page.wait_for_timeout(800)
        cov_metric = page.locator("text=90% Conformal Coverage")
        cov_metric.scroll_into_view_if_needed()
        assert cov_metric.count() >= 1
        page.wait_for_timeout(400)
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard_proof.png"), full_page=True)

        # 4. Trust Receipt tab
        page.get_by_role("tab", name="Trust Receipt (JSON)").click()
        page.wait_for_timeout(600)
        assert page.locator("text=Download Trust Receipt JSON").count() >= 1

        browser.close()

    if console_errors or page_errors:
        print("Console errors:", console_errors)
        print("Page errors:", page_errors)
        return 1

    print("Playwright QA passed: 0 console errors, 0 page errors, 4 screenshots saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
