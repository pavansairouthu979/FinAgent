"""Run against a disposable seeded DB. Uses simulated data only."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import uuid, os, shutil

dest = Path("screenshots")
dest.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = browser.new_page(viewport={"width": 1440, "height": 980})
    p.set_default_timeout(75000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    def click(text):
        p.get_by_text(text, exact=True).first.click()

    def shot(name):
        p.wait_for_timeout(1600)
        p.screenshot(path=str(dest / (name + ".png")), full_page=True)
        print(name, flush=True)

    def logout():
        p.get_by_role("button", name="Sign out").click()

    p.goto(os.getenv("WEB_URL", "http://127.0.0.1:5173"))
    p.locator(".signin").wait_for()
    shot("welcome")
    click("customer")
    p.locator(".kpis").wait_for()
    shot("customer")
    click("Report a payment")
    click("TX-01-002")
    p.locator("textarea").fill("I was charged twice")
    click("Start investigation")
    p.locator(".citation").wait_for()
    shot("investigation")
    tid = p.locator("h1").inner_text().split("#")[-1]
    p.locator("textarea").fill("What is next?")
    click("Send")
    p.locator(".bubble").filter(has_text="What is next?").wait_for()
    logout()
    click("analyst")
    p.locator(".kpis").wait_for()
    shot("analyst")
    click("Review cases")
    click("#" + tid)
    click("Assign to me")
    p.locator(".step").filter(has_text="Assign to me").wait_for()
    p.on("dialog", lambda dlg: dlg.accept())
    click("Approve refund")
    p.get_by_text("Resolved", exact=True).first.wait_for()
    shot("approved")
    click("Evaluation")
    p.get_by_text("Investigation checks").wait_for()
    shot("evaluation")
    p.set_viewport_size({"width": 390, "height": 844})
    assert p.evaluate("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    browser.close()
