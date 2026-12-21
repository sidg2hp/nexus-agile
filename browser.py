"""Verify stale-plan recovery against a running demo using an isolated browser."""

import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv("BROWSER"))
    page = browser.new_page(viewport={"width": 1340, "height": 910})
    page.set_default_timeout(10000)
    page.goto(os.getenv("APP_URL", "http://127.0.0.1:8021/"))

    def click(label):
        page.get_by_text(label, exact=True).click()

    click("Review 4 changes")
    click("Approve assignee changes")
    click("Edit first ticket in Jira")
    click("Apply approved changes")
    expect(page.locator("dialog")).to_contain_text("changed since approval")
    click("Replan")
    click("Review 4 changes")
    click("Approve assignee changes")
    click("Apply approved changes")
    expect(page.get_by_text("Completed", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    browser.close()
