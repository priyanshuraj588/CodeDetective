"""Optional local browser regression. Run pytest backend/tests/check_evidence_ui.py with Chromium."""

import os
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from backend.app.evidence.integrity import project_report


def test_evidence_cards():
    root = Path("frontend").resolve()
    report = {
        "repository_id": 1,
        "commit_hash": "a" * 40,
        "status": "unverified",
        "mode": "offline",
        "issue": "example",
        "findings": [],
        "rejected": [],
        "affected": {},
        "history": [],
        "next_steps": [],
        "records": [],
    }
    for i, raw in enumerate(['password="fixtureOnly"', "def café(): return 1"], 1):
        report["records"].append(
            {
                "repository_id": 1,
                "commit_hash": report["commit_hash"],
                "file_path": "a.py",
                "symbol_id": f"a.example{i}",
                "evidence_id": f"E{i}",
                "start_line": i,
                "end_line": i,
                "verification_status": "verified source",
                "source_excerpt": raw,
                "content_hash": sha256(raw.encode()).hexdigest(),
            }
        )
    data = project_report(report, fresh=True)
    responses = {"/api/health": {"approved": []}, "/api/repositories": [], "/api/reports/1": data}

    def intercept(route):
        url = urlsplit(route.request.url)
        if url.hostname != "localhost":
            route.abort()
        elif url.path in responses:
            route.fulfill(json=responses[url.path])
        else:
            path = (root / (url.path.lstrip("/") or "index.html")).resolve()
            if path.is_relative_to(root) and path.is_file():
                route.fulfill(path=path)
            else:
                route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.environ.get("CD_BROWSER", "chrome"))
        page = browser.new_page()
        page.route("**/*", intercept)
        page.goto("http://localhost/", wait_until="networkidle")
        page.evaluate("report(1)")
        first = page.locator("#E1")
        assert "Redacted excerpt" in first.inner_text()
        assert "verified source" not in first.inner_text()
        assert "fixtureOnly" not in page.content()
        assert "verified source" in page.locator("#E2").inner_text()
        for card in [first, page.locator("#E2")]:
            shown = card.locator("pre code").text_content()
            card.locator("summary").click()
            assert sha256(shown.encode()).hexdigest() in card.inner_text()
        browser.close()
