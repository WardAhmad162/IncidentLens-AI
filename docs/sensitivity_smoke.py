"""Run after starting FastAPI and Vite. Set CAPTURE to a directory for recording."""

import os
import shutil
from playwright.sync_api import sync_playwright

capture = os.getenv("CAPTURE")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    for width in [1440] if capture else [1440, 390]:
        size = dict(width=width, height=960)
        page = b.new_page(
            viewport=size,
            **(
                dict(record_video_dir=capture, record_video_size=size)
                if capture
                else {}
            ),
        )
        page.set_default_timeout(6000)
        page.goto("http://127.0.0.1:5173")

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        def cue(text):
            if capture:
                page.evaluate(
                    """msg=>{let d=document.querySelector('#caption')||document.createElement('div');d.id='caption';document.body.append(d);d.style='position:fixed;bottom:0;left:0;right:0;text-align:center;background:#14364a;color:white;padding:16px;font:600 22px Arial;z-index:999;pointer-events:none';d.textContent=msg}""",
                    text,
                )
                page.wait_for_timeout(2100)

        page.get_by_text("Deterministic fixture demo").wait_for()
        assert "7 seconds" in page.locator(".insight").inner_text()
        cue(
            "Team Navy   /   IncidentLens AI     •     Synthetic checkout outage     •     38% HTTP 503 responses"
        )
        cue(
            "Compare five minutes on each side of the release. The first error followed it by seven seconds."
        )
        select = page.get_by_label("Exclude evidence")
        select.select_option("E03")
        page.locator("#E03.excluded").wait_for()
        assert page.locator("aside").count() == 1
        cue(
            "Remove E03. The second explanation loses its only supporting signal and drops out."
        )
        click("Restore all")
        assert page.locator("aside").count() == 2
        click("Import incident")
        cue(
            "Import new CSV or JSON telemetry for local analysis. No external provider sees this data."
        )
        click("Load example")
        click("Preview events")
        page.get_by_text("5 events · database, identity", exact=False).wait_for()
        cue(
            "Five observations from two services. Normalize timestamps and assign stable evidence IDs."
        )
        click("Analyze locally")
        page.get_by_text("Rule-based analysis").wait_for()
        original = page.locator("aside").inner_text()
        assert "low confidence" in original.lower()
        cue(
            "A certificate rotated. A failed TLS handshake and authentication errors followed."
        )
        click("E05")
        cue(
            "Replica B passed its check. That conflicting observation limits confidence."
        )
        page.evaluate("window.scrollTo(0,0)")
        select.select_option("E05")
        page.locator("#E05.excluded").wait_for()
        assert "moderate confidence" in page.locator("aside").inner_text().lower()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if capture:
            page.evaluate("document.querySelector('#caption').remove()")
            page.screenshot(path="docs/sensitivity.png", full_page=True)
        cue(
            "What if E05 were missing? The local engine recomputes the finding from the remaining evidence."
        )
        cue(
            "Confidence rises from low to moderate. Losing counterevidence can make a claim look stronger."
        )
        cue(
            "This tests sensitivity to missing evidence. It cannot tell us what caused the outage."
        )
        with page.expect_download() as download:
            click("Export Markdown ↓")
        text = download.value.path().read_text()
        assert "Excluded evidence: E05" in text and "Moderate confidence" in text
        assert "replica B" not in text and "E01, E02, E04" in text
        cue(
            "The Markdown handoff includes the exclusion and active evidence IDs. Raw log messages stay out."
        )
        click("Restore all")
        assert page.locator("aside").inner_text() == original
        cue("Restore all evidence. The original low-confidence finding returns.")
        page.locator("input[type=checkbox]").first.check()
        cue(
            "Compare certificate chains across replicas. The checklist runs no commands."
        )
        page.get_by_label("Scenario").select_option("sparse")
        page.get_by_text("Insufficient evidence to rank", exact=False).wait_for()
        cue(
            "One isolated error cannot establish a cause. Collect traces and recent changes."
        )
        cue(
            "Local analysis works offline. Live model and search quality remain unverified."
        )
        page.close()
        print(width, "sensitivity, restore and download passed")
    b.close()
