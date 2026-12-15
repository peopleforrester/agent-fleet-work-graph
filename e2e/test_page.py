# ABOUTME: End-to-end test of the page in Chrome: it loads the committed snapshot into Relate (WASM
# ABOUTME: from jsDelivr) and answers every committed question. Needs Chrome and the network.
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ["stranded-districts", "stalls", "fail-alike", "district-to-merged"]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="module")
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    thread.join()


@pytest.fixture(scope="module")
def page(site):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.goto(f"{site}/page/")
        page.wait_for_function(
            "['ready', 'failed'].includes(document.body.dataset.state)", timeout=180_000
        )
        page.errors = errors
        yield page
        browser.close()


def test_the_page_loads_every_run_of_the_snapshot_into_relate(page):
    rows = json.loads((ROOT / "data" / "snapshot.json").read_text())["history"]["rows"]
    status = page.text_content("#status")
    assert page.evaluate("document.body.dataset.state") == "ready", status
    assert page.errors == []
    assert int(page.evaluate("document.body.dataset.runs")) == len(rows)
    assert int(page.evaluate("document.body.dataset.rels")) > 5 * len(rows)
    assert f"Loaded {len(rows):,} runs" in status


@pytest.mark.parametrize("question", QUESTIONS)
def test_the_page_answers_each_committed_question(page, question):
    section = page.locator(f'section[data-question="{question}"]')
    query = (ROOT / "queries" / f"{question}.cypher").read_text().strip()
    assert section.locator("pre").text_content() == query
    section.locator("button").click()
    section.locator(".answer table").wait_for()
    assert section.locator(".answer table tbody tr").count() > 0
    assert section.locator(".answer .error").count() == 0
    assert page.errors == []
