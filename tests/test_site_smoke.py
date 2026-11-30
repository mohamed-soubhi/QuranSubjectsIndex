"""Browser smoke tests for the static site.

These load each page in headless Chromium from a local HTTP server and check
the things a visitor actually relies on: no JavaScript errors, the explorer
renders and searches, ayah popovers open, book search and deep links work,
and the mobile nav stays on screen.

Requires `pip install playwright` plus a browser: either `playwright install
chromium`, or a locally installed Chrome/Edge. Skipped when neither exists.
"""

import functools
import http.server
import os
import shutil
import socketserver
import subprocess
import sys
import threading
from urllib.parse import quote

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["index.html", "index_en.html", "book.html", "book_en.html", "report.html", "report_en.html", "404.html"]
MOBILE = {"width": 375, "height": 740}


def test_inline_scripts_parse():
    """Fast check that needs only Node: every inline script must parse."""
    if not shutil.which("node"):
        pytest.skip("Node.js not installed")
    script = os.path.join(ROOT, "scripts", "check_inline_js.py")
    result = subprocess.run([sys.executable, script], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr


@pytest.fixture(scope="module")
def base_url():
    handler = functools.partial(_QuietHandler, directory=ROOT)
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_address[1]}/"
        server.shutdown()


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        last_error = None
        for options in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
            try:
                b = p.chromium.launch(**options)
                break
            except Exception as exc:  # browser binary not installed
                last_error = exc
        else:
            pytest.skip(f"No Chromium browser available: {last_error}")
        yield b
        b.close()


@pytest.fixture
def open_page(browser, base_url):
    """Opens a page and collects JS errors and failed same-origin requests."""
    pages = []

    def _open(path, viewport=None):
        page = browser.new_page(viewport=viewport or {"width": 1280, "height": 800})
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on("response", lambda r: page.errors.append(f"HTTP {r.status} {r.url}")
                if r.status >= 400 and r.url.startswith(base_url) else None)
        page.goto(base_url + path, wait_until="load")
        pages.append(page)
        return page

    yield _open
    for page in pages:
        page.close()


@pytest.mark.parametrize("path", PAGES)
def test_page_loads_without_errors(open_page, path):
    page = open_page(path)
    page.wait_for_timeout(300)
    assert page.errors == []


@pytest.mark.parametrize("path", ["index.html", "index_en.html"])
def test_explorer_renders_and_searches(open_page, path):
    page = open_page(path)
    page.wait_for_selector("#topicsContainer .topic-card", timeout=10000)
    assert page.locator("#topicsContainer .topic-card").count() > 0

    before = page.inner_text("#resultsCount")
    page.fill("#topicSearch", "الصلاة")
    page.wait_for_function("(b) => document.getElementById('resultsCount').innerText !== b", arg=before)
    assert page.locator("#topicsContainer .topic-card").count() > 0
    assert "الصلاة" in page.inner_text("#resultsCount")

    page.hover("#topicsContainer .a-ref >> nth=0")
    page.wait_for_function("document.querySelector('#popoverBody .popover-ayah-item')", timeout=10000)
    assert page.errors == []


@pytest.mark.parametrize("path", ["book.html", "book_en.html"])
def test_book_search_and_popover(open_page, path):
    page = open_page(path)
    page.fill("#filterInput", "الصلاة")
    page.wait_for_function("document.getElementById('searchCounter').innerText.includes('/')")
    assert page.locator(".search-hit").count() > 0

    page.click(".a-ref >> nth=0")
    page.wait_for_function("document.querySelector('#popoverBody .popover-ayah-item')", timeout=10000)
    assert page.errors == []


@pytest.mark.parametrize("path", ["book.html", "book_en.html"])
def test_book_deep_link_from_explorer(open_page, path):
    page = open_page(f"{path}?page=15&q={quote('الصلاة')}#page-15")
    page.wait_for_function("document.getElementById('searchCounter').innerText.includes('/')", timeout=5000)
    assert page.locator(".search-hit").count() > 0


@pytest.mark.parametrize("path", ["index.html", "index_en.html", "book.html", "book_en.html", "report.html", "report_en.html"])
def test_mobile_nav_stays_on_screen(open_page, path):
    page = open_page(path, viewport=MOBILE)
    offscreen = page.evaluate("""() => [...document.querySelectorAll(
          '.global-nav-container > *, .global-nav-container > * > *')]
        .filter(e => getComputedStyle(e).display !== 'none' && getComputedStyle(e).position !== 'absolute')
        .filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); })
        .map(e => e.className)""")
    assert offscreen == []
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.click("#navMobileToggle")
    assert page.locator("#navCenterMenu").is_visible()


@pytest.mark.parametrize("path", ["index.html", "index_en.html", "book.html", "book_en.html"])
def test_ayah_key_keyboard_access(open_page, path):
    page = open_page(path)
    page.wait_for_selector(".a-ref", timeout=10000)
    ref = page.locator(".a-ref").first
    assert ref.get_attribute("tabindex") == "0"
    assert ref.get_attribute("role") == "button"

    ref.focus()
    page.keyboard.press("Enter")
    page.wait_for_function("document.querySelector('#popoverBody .popover-ayah-item')", timeout=10000)
    assert page.locator("#ayahPopover").is_visible()

    page.keyboard.press("Escape")
    assert not page.locator("#ayahPopover").is_visible()
    assert page.evaluate("document.activeElement.classList.contains('a-ref')")
    assert page.errors == []


@pytest.mark.parametrize("path", PAGES)
def test_page_has_one_h1_and_labelled_controls(open_page, path):
    page = open_page(path)
    assert page.locator("h1").count() == 1
    unlabelled = page.evaluate("""() => [...document.querySelectorAll('input, select, textarea, button')]
        .filter(el => !(el.labels?.length || el.getAttribute('aria-label') || el.title || el.innerText.trim()))
        .map(el => el.outerHTML.slice(0, 80))""")
    assert unlabelled == []
