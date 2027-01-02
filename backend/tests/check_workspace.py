"""Optional real-browser checks. Uses only temporary indexes and inert authored data."""

import json
import os
import socket
import threading
from pathlib import Path

import uvicorn
from alembic.command import upgrade
from alembic.config import Config
from git import Actor, Repo
from playwright.sync_api import sync_playwright

from backend.app.core.config import settings
from backend.app.main import app


def test_workspace(tmp_path, monkeypatch):
    upgrade(Config("alembic.ini"), "head")
    root = tmp_path / "price-history"
    repo = Repo.init(root)
    actor = Actor("Fixture", "fixture@example.org")
    for formula in ("subtotal * percent / 100", "percent"):
        (root / "pricing.py").write_text(
            "def discount_total(subtotal, percent):\n    return subtotal - " + formula + "\n"
        )
        repo.index.add(["pricing.py"])
        repo.index.commit("Apply " + formula, author=actor, committer=actor)
    monkeypatch.setattr(settings, "approved", [Path("examples/buggy-demo-repository"), root])
    monkeypatch.setattr("backend.app.api.routes.available", lambda: False)
    monkeypatch.setattr("backend.app.sandbox.executor.docker", lambda *a, **k: (1, b""))
    with socket.socket() as sock, sync_playwright() as pw:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            browser = pw.chromium.launch(channel=os.environ.get("CD_BROWSER", "chrome"))
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("response", lambda r: errors.append(r.status) if r.status >= 400 else None)
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.set_default_timeout(10000)
            page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}", wait_until="networkidle")

            def open_page(name):
                page.locator(f'nav button[data-value="{name}"]').click()

            # A disconnected event stream must recover through GET without a second POST.
            posts = []
            page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
            page.route(
                "**/api/jobs/*/events",
                lambda route: route.fulfill(
                    content_type="text/event-stream", body=": interrupted\n\n"
                ),
                times=1,
            )
            page.get_by_text("Index folder").first.click()
            page.wait_for_selector("#chart")
            assert len(posts) == 1
            page.keyboard.press("Control+k")
            assert page.locator("#term").evaluate("el=>document.activeElement===el")
            page.locator("#term").fill("discount_total")
            page.locator("#retrieval").select_option("keyword")
            page.keyboard.press("Enter")
            page.locator("#details pre").first.wait_for()
            page.locator("#menu").click()
            assert not page.locator("nav").is_visible()
            page.locator("#menu").click()
            open_page("Git history")
            page.get_by_text("Synthetic fixture").wait_for()
            page.locator("#details pre").first.filter(has_text="subtotal * percent").wait_for()
            assert page.locator("#timeline button").count() == 5
            open_page("Explorer")
            page.get_by_text("pricing.py", exact=True).first.click()
            page.locator("#sourceView pre").filter(has_text="subtotal - percent").wait_for()
            for name in ("Code DNA", "Blast radius"):
                open_page(name)
                page.wait_for_selector("#network canvas")
                assert page.evaluate("cy.edges().length") > 0
            open_page("Code DNA")
            page.select_option("#relation", "CALLS")
            assert page.evaluate(
                "cy.edges().length>0 && cy.edges().every(e=>e.data('type')==='CALLS')"
            )
            page.get_by_text("Fit graph", exact=True).click()
            for _ in range(2):
                open_page("Investigate")
                page.locator("#issueForm button").click()
                page.wait_for_selector("#E1")
                assert "Proof Before Patch" in page.locator("#view").inner_text()
            for link in page.locator("#tools a").all():
                with page.expect_download() as download:
                    link.click()
                content = download.value.path().read_text()
                assert "discount_total" in content
                if download.value.suggested_filename.endswith(".json"):
                    assert json.loads(content)["mode"] == "deterministic"
            open_page("Replay")
            page.fill("#filterReports input", "unknown issue")
            page.locator("#filterReports button").click()
            page.get_by_text("No matching investigations.").wait_for()
            page.fill("#filterReports input", "DISCOUNT_TOTAL")
            page.locator("#filterReports button").click()
            page.locator("#comparison button").click()
            page.wait_for_selector("#comparisonResult article")
            open_page("Sandbox")
            page.get_by_text("Rootless Docker unavailable", exact=True).wait_for()
            page.locator("#add").click()
            page.locator("#choices button").last.click()
            page.get_by_text("Index repository", exact=True).click()
            page.wait_for_selector("#chart")
            open_page("Git history")
            page.get_by_text("HEAD blame").wait_for()
            page.fill("#filterCommits", "percent / 100")
            assert page.locator("#timeline button").count() == 1
            page.locator("#compare").select_option(index=2)
            with page.expect_response(
                lambda r: "/history?" in r.url and "base=" in r.url
            ) as response:
                page.locator("#trace button").click()
            history = response.value.json()
            assert "-    return subtotal - subtotal *" in history["diff"], history
            page.locator("#details pre").first.filter(has_text="subtotal * percent").wait_for()
            if os.getenv("CD_SCREENSHOTS") == "1":
                page.screenshot(path="docs/screenshots/history.png")
            for width in (1440, 1280, 820, 390):
                page.set_viewport_size({"width": width, "height": 830})
                for name in page.locator("nav button").all_text_contents():
                    open_page(name)
                    page.wait_for_timeout(300)
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                        name,
                        width,
                    )
            assert not errors, errors
            browser.close()
        finally:
            server.should_exit = True
            thread.join(5)
