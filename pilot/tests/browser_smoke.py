"""Optional local Chromium checks. No connection to the server or provider."""

import os
from threading import Thread

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.exceptions import NotFound
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.serving import make_server

from pilot.kbot_pilot import create_app


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=os.getenv("KBOT_CHROMIUM"))
        yield chromium
        chromium.close()


@pytest.mark.parametrize("width,height", [(1280, 800), (375, 667)])
def test_pilot_browser(browser, tmp_path, width, height):
    app = create_app({"INBOX_DB": tmp_path / "inbox.sqlite3"})
    mounted = DispatcherMiddleware(NotFound(), {"/kbot-pilot": app})
    server = make_server("127.0.0.1", 0, mounted, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    page = browser.new_page(viewport={"width": width, "height": height})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{server.server_port}/kbot-pilot/")
        launch = page.get_by_role("button", name="Ask KBot", exact=True)
        if width < 850:
            launch.click()
        frame = page.frame_locator("iframe")
        log = frame.get_by_role("log")
        question = frame.get_by_label("Question", exact=True)
        question.fill("hi")
        question.press("Enter")
        expect(log).to_contain_text("How can I help?")
        frame.get_by_role("button", name="How much is Kiln?").click()
        expect(log).to_contain_text("$5")
        expect(log.get_by_role("link")).to_have_attribute("href", "https://zotiak.ai/")
        close = page.get_by_role("button", name="Close chat")
        close.click()
        launch.click()
        expect(log).to_contain_text("$5")

        question.fill("Can I get a refund?")
        frame.get_by_role("button", name="Send question").click()
        expect(log.get_by_role("link", name="Contact the business")).to_have_attribute(
            "href", "https://zotiak.ai/#about")
        assert not app.test_client().get("/kbot/inbox").json["items"]
        frame.locator("summary").click()
        frame.locator("[name=contact]").fill("alex@example.com")
        question.fill("hi, is anyone there?")
        question.press("Enter")
        expect(log.locator("p").last).to_contain_text("How can I help?")
        assert not app.test_client().get("/kbot/inbox").json["items"]
        question.fill("hello, anyone around?")
        question.press("Enter")
        expect(log.locator("p").last).to_contain_text("How can I help?")
        assert not app.test_client().get("/kbot/inbox").json["items"]
        question.fill("Am I talking to a bot?")
        question.press("Enter")
        expect(log).to_contain_text("automated assistant")
        expect(log.locator("p").last.get_by_role("link", name="Contact the business")).to_have_attribute(
            "href", "https://zotiak.ai/#about")
        assert not app.test_client().get("/kbot/inbox").json["items"]
        question.fill("Can I get a refund?")
        question.press("Enter")
        expect(log).to_contain_text("Queued in the pilot test inbox")
        item, = app.test_client().get("/kbot/inbox").json["items"]
        assert item["question"] == "Can I get a refund?" and item["contact"] == "alex@example.com"
        frame.locator("summary").click()
        expect(frame.locator("[name=contact]")).to_have_value("")
        frame.get_by_role("button", name="Queue human request").click()
        expect(log.get_by_text("Queued in the pilot test inbox", exact=False)).to_have_count(2)
        assert frame.locator("body").evaluate("body => body.scrollWidth <= innerWidth")
        box = page.locator("iframe").bounding_box()
        assert box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= width

        page.route("**/kbot/ask", lambda route: route.abort())
        question.fill("What is Kiln?")
        question.press("Enter")
        expect(log).to_contain_text("confirm that request")
        expect(question).to_have_value("What is Kiln?")
        expect(frame.get_by_role("link", name="Contact Zotiak directly")).to_be_visible()
        close.click()
        page.get_by_role("link", name="View test inbox").click()
        expect(page.locator("article")).to_have_count(2)
        expect(page.locator("article").filter(has_text="Can I get a refund?")).to_contain_text("alex@example.com")
        assert not errors
    finally:
        page.close()
        server.shutdown()
        thread.join()
        server.server_close()
