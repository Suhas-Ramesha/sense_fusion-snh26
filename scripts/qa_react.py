"""Playwright QA for SenseFusion React + FastAPI app on port 8000."""

from __future__ import annotations

from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

OUT_DIR = Path("docs/screenshots")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto("http://127.0.0.1:8000", wait_until="networkidle")
        page.wait_for_selector("text=Run demo", timeout=30000)
        page.wait_for_timeout(1400)
        page.screenshot(path=str(OUT_DIR / "react_healthy.png"), full_page=True)

        # Switch to Exp B (45 recordings) and Exp C (UCI AI4I 2020)
        page.select_option('select[aria-label="Experiment"]', "B")
        page.wait_for_timeout(1200)
        assert page.locator("text=45 Recordings").count() >= 1

        page.select_option('select[aria-label="Experiment"]', "C")
        page.wait_for_timeout(1200)
        assert page.locator("text=UCI AI4I 2020").count() >= 1
        page.select_option('select[aria-label="Experiment"]', "B")
        page.wait_for_timeout(1000)

        # Test Tutorial Spotlight & Common Queries
        page.get_by_role("button", name="Tutorial").click()
        page.wait_for_timeout(500)
        assert page.locator("text=TUTORIAL · STEP 1 OF 5").count() >= 1
        page.get_by_role("button", name="Next").click()
        page.wait_for_timeout(450)
        assert page.locator("text=TUTORIAL · STEP 2 OF 5").count() >= 1
        page.screenshot(path=str(OUT_DIR / "react_tutorial_spotlight.png"), full_page=True)
        page.get_by_role("button", name="Close", exact=True).click()
        page.wait_for_timeout(200)

        page.get_by_role("button", name="Common Queries (10)").click()
        page.wait_for_timeout(400)
        assert page.locator("text=Q10").count() >= 1
        page.get_by_role("button", name="Close", exact=True).click()
        page.wait_for_timeout(200)

        # Toggle Kill Vibration and verify oscilloscope
        page.get_by_text("Kill Vibration").click()
        page.wait_for_timeout(800)
        assert page.locator("text=What the Broken Sensor Sent").count() >= 1
        page.screenshot(path=str(OUT_DIR / "react_breakit_exp_b.png"), full_page=True)

        browser.close()

    if console_errors or page_errors:
        print("Console errors:", console_errors)
        print("Page errors:", page_errors)
        return 1
    print("React + FastAPI Playwright QA passed: 0 console errors, 0 page errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
