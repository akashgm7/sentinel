"""Run explicitly on an idle local demo stack after browser.py."""

import shutil
import subprocess

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    page.goto("http://127.0.0.1:8000")
    page.get_by_text("Enter demo").click()
    page.get_by_text("Live", exact=True).wait_for()
    page.locator("aside").get_by_text("Reports").click()
    link = page.locator('a[href$="/pdf"]').first
    href = link.get_attribute("href")
    restart = subprocess.Popen(["docker", "compose", "restart", "app"])
    page.get_by_text("Polling", exact=True).wait_for(timeout=20000)
    assert restart.wait(timeout=40) == 0
    page.get_by_text("Live", exact=True).wait_for(timeout=30000)
    page.reload()
    assert link.get_attribute("href") == href
    assert page.request.get("http://127.0.0.1:8000" + href).body().startswith(b"%PDF")
    browser.close()
    print("Reconnected, session and report persisted")
