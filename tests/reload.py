"""Lose the response after a real commit, then reload the page and retry."""

import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


def check(browser):
    page = browser.new_page()
    text = f"Leave the spare key at desk {uuid4().hex[:8]}."
    attempts = []

    def intercept(route):
        if route.request.method != "POST":
            route.continue_()
            return
        attempts.append(route.request.post_data_json)
        if len(attempts) == 1:
            response = route.fetch()
            assert response.status == 201
            route.abort("connectionreset")
        else:
            route.continue_()

    page.route("**/notes/", intercept)
    page.goto("http://127.0.0.1:8000/")
    expect(page.locator("#status")).to_have_text("Live")
    page.get_by_role("textbox").fill(text)
    page.get_by_role("button", name="Leave note").click()
    expect(page.locator("#notice")).to_contain_text("No confirmation")
    page.reload()
    expect(page.locator("#notice")).to_contain_text("Unconfirmed note")
    expect(page.get_by_role("textbox")).to_have_value(text)
    assert len(attempts) == 1
    page.get_by_role("button", name="Retry").click()
    expect(page.locator("#notice")).to_have_text("Already saved.")
    assert len(attempts) == 2 and attempts[0] == attempts[1]
    page.reload()
    expect(page.get_by_role("textbox")).to_have_value("")
    expect(page.get_by_text(text, exact=True)).to_have_count(1)
    print("PASS: lost response, reload, same ID, one saved note, cleared draft")


if __name__ == "__main__":
    with sync_playwright() as engine:
        chrome = engine.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        try:
            check(chrome)
        finally:
            chrome.close()
