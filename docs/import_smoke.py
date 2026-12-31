"""Run from repository root against the Vite server."""

import json
import shutil
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    for width in [1440, 390]:
        page = browser.new_page(viewport=dict(width=width, height=960))
        page.set_default_timeout(5000)
        page.goto("http://127.0.0.1:5173/")

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        click("Import incident")
        page.get_by_label("Incident content").fill("[]")
        click("Preview events")
        page.get_by_role("alert").wait_for()
        page.get_by_label("Incident file").set_input_files(
            "frontend/public/rotation.csv"
        )
        click("Preview events")
        page.get_by_text("5 events · database, identity", exact=False).wait_for()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        click("Analyze locally")
        page.get_by_text("Rule-based analysis").wait_for()
        assert (
            page.locator("article").count() == 5
            and not page.locator("button.primary").is_visible()
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.get_by_label("Filter evidence").select_option("critical")
        click("E05")
        assert page.locator(".focus").get_attribute("id") == "E05"
        assert page.locator("article").count() == 5
        page.locator("input[type=checkbox]").first.check()
        click("Import incident")
        page.get_by_label("Incident content").fill(
            json.dumps(
                [
                    dict(
                        timestamp="2027-01-01T00:00:00Z",
                        kind="alert",
                        severity="error",
                        service="api",
                        message="HTTP 500",
                    )
                ]
            )
        )
        click("Preview events")
        click("Analyze locally")
        page.get_by_text("Insufficient evidence to rank", exact=False).wait_for()
        assert not page.locator("input[type=checkbox]").first.is_checked()
        click("Reset to demo")
        page.get_by_text("Invalid database hostname in v2").wait_for()
        print(width, "passed")
        page.close()
    browser.close()
