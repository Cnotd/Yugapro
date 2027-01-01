"""Optional browser test with isolated storage and a simulated upload."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from src.web_api import create_app


def exercise(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.wait_for_function("document.querySelector('#demo-score').textContent.includes('/ 100')")
    initial = page.inner_text("#demo-score")
    assert page.locator(".pose-card").count() == 5
    if os.getenv("YOGA_SCREENSHOT"):
        page.screenshot(path=os.environ["YOGA_SCREENSHOT"])
    page.locator("#bend").fill("12")
    page.wait_for_function("""initial => {
        const score = document.querySelector('#demo-score').textContent
        return score.includes('/ 100') && score !== initial
    }""", arg=initial)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.body.scrollWidth") <= 390
    page.click("#nav-register")
    for field, value in [("username", "tester"), ("email", "test@example.org"),
                         ("password", "fixture-only")]:
        page.fill("#register-" + field, value)
    page.click("#register-form button")
    page.locator("#page-assessment").wait_for(state="visible")
    page.reload(wait_until="networkidle")
    page.locator("#nav-logout").wait_for(state="visible")
    page.click("[data-page=assessment]")
    page.set_input_files("#video-input", {"name": "练习.mp4", "mimeType": "video/mp4",
                                          "buffer": b"fixture"})
    page.click("#assess-btn")
    page.locator("#result-section").wait_for(state="visible")
    assert "测试数据" in page.inner_text("#result-source")
    assert page.evaluate("document.body.scrollWidth") <= 390
    page.click("[data-page=history]")
    page.locator(".history-card").wait_for(state="visible")
    assert "测试数据" in page.inner_text("#history-list")
    page.click("#nav-logout")
    page.locator("#nav-login").wait_for(state="visible")
    assert not page.evaluate("localStorage.getItem('yoga_auth_session')")
    assert not errors, errors


def main():
    with TemporaryDirectory() as tmp, patch.dict(
        os.environ, YOGA_DB_PATH=str(Path(tmp) / "test.db"), YOGA_UPLOAD_DIR=tmp,
        YOGA_TEST_MODE="1", YOGA_FEEDBACK="rules", DEFAULT_ADMIN_PASSWORD="",
    ), sync_playwright() as pw:
        server = make_server("127.0.0.1", 0, create_app(), threaded=True)
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            page = browser.new_page(viewport={"width": 1360, "height": 980})
            page.set_default_timeout(8000)
            page.goto(f"http://127.0.0.1:{server.server_port}", wait_until="networkidle")
            exercise(page)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
