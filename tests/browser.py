"""Optional end-to-end test. Uses only synthetic data and a disposable SQLite file."""

import os
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server


def walkthrough(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url + "/demo")
    page.wait_for_selector("#results .card")
    assert page.locator("#profileFile").count() == 0
    page.goto(url)
    page.fill("#name", "applicant")
    page.fill("#password", "local test account")
    page.click("[value=register]")
    page.wait_for_selector("#results .card")
    page.click(".profile summary")
    page.fill("[data-profile=major]", "Computer science")
    page.fill("[data-profile=achievements]", "Won a science award.")
    page.fill("[data-profile=objective]", "I plan to study computing.")
    page.click("#match")
    page.wait_for_selector('#saved:has-text("Saved")')
    page.reload()
    page.wait_for_selector("#results .card")
    assert page.input_value("[data-profile=major]") == "Computer science"
    for width in [1280, 390]:
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.body.scrollWidth") <= width
    page.select_option("#order", "date")
    page.locator("#results button").first.click()
    page.wait_for_selector("#editor")
    page.fill("#prompt", "How has your science leadership helped your team?")
    page.locator("#editor details summary").first.click()
    page.locator("#facts input").first.check()
    page.click("#useFacts")
    page.click("#outline")
    assert "science award" in page.input_value("#essay")
    assert "study computing" in page.input_value("#essay")
    page.click("#undo")
    assert page.input_value("#essay") == ""
    page.fill("#portal", "https://sponsor.example/apply")
    page.fill("#essay", "Test final essay")
    assert page.is_visible("#apply")
    with page.expect_download() as download:
        page.click("#packet")
    assert "Test final essay" in download.value.path().read_text(encoding="utf8")
    page.fill("#date", "2099-04-01")
    page.click("#home")
    with page.expect_download() as calendar:
        page.click("#calendar")
    assert "20990401" in calendar.value.path().read_text(encoding="utf8")
    page.click(".deadline")
    page.click("#submitted")
    page.click("#home")
    page.wait_for_selector('#saved:has-text("Saved")')
    assert page.inner_text("#pending") == "1" and page.is_disabled("#calendar")
    assert not errors, errors


def main():
    with TemporaryDirectory() as folder:
        os.environ["DATABASE_URL"] = (
            f"sqlite:///{Path(folder).as_posix()}/browser.sqlite"
        )
        from folio.catalog.ingest import load
        from folio.storage.database import engine
        from folio.web.app import app

        load(
            "Partner",
            [{"title": "Science Award", "url": "https://sponsor.example/award"}],
        )
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                page = browser.new_page()
                page.set_default_timeout(8000)
                walkthrough(page, f"http://127.0.0.1:{server.server_port}")
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
            engine.dispose()
    print("Guest and personal workflows passed")


if __name__ == "__main__":
    main()
