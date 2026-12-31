from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1440, "height": 950})
    page.goto("http://127.0.0.1:5173")
    page.get_by_text("Invalid database hostname in v2").wait_for()
    assert "7 seconds" in page.locator(".insight").inner_text()
    assert "moderate confidence" in page.locator("aside").first.inner_text().lower()
    assert "low confidence" in page.locator("aside").last.inner_text().lower()
    assert "Deterministic demo" in page.locator(".stats").inner_text()
    for chip in page.locator("aside .chip").all():
        chip.click()
        assert page.locator(".focus").get_attribute("id") == chip.inner_text()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(Path(__file__).with_name("dashboard.png")), full_page=True)
    page.get_by_label("Filter evidence").select_option("critical")
    assert page.locator("article").count() == 1
    page.locator(".chip").first.click()
    assert page.locator(".focus").get_attribute("id") == "E02"
    page.locator("input").first.check()
    page.get_by_label("Scenario").select_option("queue")
    page.get_by_text("Worker pool saturation").wait_for()
    assert not page.locator("input").first.is_checked()
    page.get_by_label("Scenario").select_option("sparse")
    page.get_by_text("Insufficient evidence to rank", exact=False).wait_for()
    assert page.locator("aside").count() == 0
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    page.screenshot(path=str(Path(__file__).with_name("mobile.png")), full_page=True)
    browser.close()
    print("Browser checks passed")
