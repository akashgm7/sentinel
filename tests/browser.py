import os
import shutil

from playwright.sync_api import sync_playwright

errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = b.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda e: errors.append(e.text) if e.type == "error" else None)
    page.on("dialog", lambda d: d.accept())
    page.goto(os.getenv("BASE_URL", "http://127.0.0.1:8000"))

    def click(text):
        page.get_by_text(text, exact=True).first.click()

    def wait(text):
        page.get_by_text(text, exact=True).first.wait_for()

    def snap(name):
        page.wait_for_timeout(450)
        page.screenshot(path="screenshots/" + name + ".png", full_page=True)

    click("Enter demo")
    wait("Runtime history")
    page.get_by_text("Process CPU",exact=True).wait_for()
    click("Test live request")
    page.get_by_text("ms round trip").first.wait_for()
    page.get_by_text("/api/v1/operations/check").first.wait_for()
    snap("operations")
    click("Overview")
    wait("All operational")
    snap("overview")
    click("Simulator")
    page.get_by_text("Payment service timeout").first.click()
    click("Start simulation")
    wait("Detected")
    wait("processor deadline exceeded")
    click("Start investigation")
    page.get_by_text("Trace and signal verified").first.wait_for()
    wait("1. Payment processor timeout")
    wait("Approve recovery")
    snap("investigation")
    click("Approve recovery")
    wait("Resolved")
    click("Generate report")
    with page.expect_download() as download:
        click("PDF")
    assert download.value.path().read_bytes().startswith(b"%PDF")
    click("Audit")
    page.get_by_text("Verification passed").first.wait_for()
    click("Overview")
    wait("All operational")
    for tab in [
        "Infrastructure",
        "Logs",
        "Metrics",
        "Agents",
        "Knowledge",
        "Recovery",
        "Evaluation",
        "Reports",
        "Settings",
        "Incidents",
    ]:
        page.locator("aside").get_by_text(tab, exact=True).click()
        page.wait_for_timeout(250)
        assert not page.get_by_text("Reload console").count()
        if tab == "Evaluation":
            click("Run benchmark")
            page.locator("pre").first.wait_for()
    for width in [1366, 1920, 768, 390]:
        page.set_viewport_size({"width": width, "height": 800})
        page.locator("aside a").first.click()
        page.wait_for_timeout(300)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    print(errors)
    assert not errors
    b.close()
