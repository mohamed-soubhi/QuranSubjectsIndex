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
PAGES = [
    "index.html", "index_en.html",
    "fahras_book.html", "fahras_book_en.html",
    "mujam_book.html", "mujam_book_en.html",
    "stats.html", "stats_en.html",
    "mujam_stats.html", "mujam_stats_en.html",
    "combined_stats.html", "combined_stats_en.html",
    "developers.html", "developers_en.html",
    "report.html", "report_en.html",
    "404.html",
]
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

    # Verify Book 2 loads into the explorer and book filter chips work
    page.wait_for_selector('.book-filter-btn[data-book="book_2"]', timeout=10000)
    page.wait_for_function(
        "() => { const el = document.getElementById('bookCountB2'); return el && el.textContent.trim() !== '' && el.textContent.trim() !== '(0)'; }",
        timeout=10000,
    )
    page.click('.book-filter-btn[data-book="book_2"]')
    assert page.locator('#topicsContainer .topic-card[data-book="book_2"]').count() > 0
    assert page.errors == []


@pytest.mark.parametrize("path", ["fahras_book.html", "fahras_book_en.html"])
def test_book_search_and_popover(open_page, path):
    page = open_page(path)
    page.fill("#filterInput", "الصلاة")
    page.wait_for_function("document.getElementById('searchCounter').innerText.includes('/')")
    assert page.locator(".search-hit").count() > 0

    page.click(".a-ref >> nth=0")
    page.wait_for_function("document.querySelector('#popoverBody .popover-ayah-item')", timeout=10000)
    assert page.errors == []


@pytest.mark.parametrize("path", ["fahras_book.html", "fahras_book_en.html"])
def test_book_deep_link_from_explorer(open_page, path):
    page = open_page(f"{path}?page=15&q={quote('الصلاة')}#page-15")
    page.wait_for_function("document.getElementById('searchCounter').innerText.includes('/')", timeout=5000)
    assert page.locator(".search-hit").count() > 0


@pytest.mark.parametrize("old_path,new_path", [
    ("book.html", "fahras_book.html"),
    ("book_en.html", "fahras_book_en.html"),
])
def test_legacy_book_redirect_preserves_query_and_hash(open_page, old_path, new_path):
    page = open_page(f"{old_path}?page=15&q={quote('الصلاة')}#page-15")
    page.wait_for_url(f"**/{new_path}?page=15*", timeout=5000)
    assert new_path in page.url and "#page-15" in page.url
    assert page.errors == []


@pytest.mark.parametrize("path", [
    "index.html", "index_en.html",
    "fahras_book.html", "fahras_book_en.html",
    "mujam_book.html", "mujam_book_en.html",
    "stats.html", "stats_en.html",
    "mujam_stats.html", "mujam_stats_en.html",
    "combined_stats.html", "combined_stats_en.html",
    "developers.html", "developers_en.html",
    "report.html", "report_en.html",
])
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


@pytest.mark.parametrize("path", ["index.html", "index_en.html", "fahras_book.html", "fahras_book_en.html"])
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


@pytest.mark.parametrize("path", ["stats.html", "stats_en.html"])
def test_stats_dashboard_renders_and_filters(open_page, path):
    page = open_page(path)
    page.wait_for_selector("#ayahStatsList .ayah-stat-card", timeout=10000)
    assert page.locator("#ayahStatsList .ayah-stat-card").count() == 25
    assert page.locator('#ayahStatsList .ayah-stat-card[data-ayah-key="2:177"]').count() == 1
    assert page.locator("#distributionChart .dist-bar-col").count() == 24
    assert page.locator("#surahStatsBody tr").count() == 114

    page.fill("#ayahSearchInput", "5:48")
    page.wait_for_function("document.querySelectorAll('#ayahStatsList .ayah-stat-card').length === 1", timeout=5000)
    assert page.locator('#ayahStatsList .ayah-stat-card[data-ayah-key="5:48"]').count() == 1

    # Switch to Untagged Ayahs tab and verify 0-tag Ayahs render cleanly
    page.fill("#ayahSearchInput", "")
    page.click('.preset-tab[data-preset="untagged"]')
    page.wait_for_selector('#ayahStatsList .ayah-card-untagged[data-ayah-key="2:1"]', timeout=5000)
    assert page.locator("#ayahStatsList .ayah-card-untagged").count() == 30
    assert page.errors == []


@pytest.mark.parametrize("path", ["fahras_book.html", "fahras_book_en.html"])
def test_book_popover_topic_tags_and_in_place_navigation(open_page, path):
    page = open_page(path)
    # Mark window so we can assert clicking a tag chip does NOT reload the page
    page.evaluate("window.__noReloadToken = 'alive'")

    # Click the 2:177 reference on page 3 (under topic 15) or first ref with multiple tags
    ref = page.locator('section[data-page="3"] .a-ref[data-s="2"][data-from="177"][data-to="177"]').first
    ref.click()
    page.wait_for_selector("#popoverBody .popover-tag-chip", timeout=10000)
    assert page.locator("#popoverBody .popover-tag-current").count() == 1

    # Click a non-current tag chip to navigate in-place
    other_chip = page.locator("#popoverBody .popover-tag-chip:not(.popover-tag-current)").first
    target_tid = other_chip.get_attribute("data-tag-tid")
    other_chip.click()

    assert page.evaluate("window.__noReloadToken") == "alive"
    assert not page.locator("#ayahPopover").is_visible()
    assert page.locator(f'[data-tid="{target_tid}"].topic-tid-active').count() == 1
    assert page.errors == []


def test_popover_stale_response_guard(open_page):
    page = open_page("fahras_book.html")
    refs = page.locator("section[data-page='2'] .a-ref")
    first_ref = refs.nth(0)
    second_ref = refs.nth(1)
    expected_s = second_ref.get_attribute("data-s")
    expected_from = second_ref.get_attribute("data-from")

    first_ref.click()
    second_ref.click()
    page.wait_for_function("document.querySelector('#popoverBody .popover-ayah-item')", timeout=10000)
    assert page.locator(f'#popoverBody .popover-ayah-item[data-ayah-key="{expected_s}:{expected_from}"]').count() == 1
    assert page.errors == []


def test_explorer_shows_tags_without_fetching_stats_json(open_page):
    page = open_page("index.html")
    requested_stats = []
    page.on("request", lambda req: requested_stats.append(req.url) if "quran_ayah_statistics.json" in req.url else None)

    page.wait_for_selector("#topicsContainer .a-ref", timeout=10000)
    page.locator("#topicsContainer .a-ref").first.click()
    page.wait_for_selector("#popoverBody .popover-tag-chip", timeout=10000)
    assert requested_stats == [], f"index.html should not fetch stats JSON, got: {requested_stats}"
    assert page.errors == []


@pytest.mark.parametrize("path", [
    "index.html",
    "fahras_book.html",
    "mujam_book.html?page=3",
    "mujam_book_en.html?page=3",
    "stats.html",
    "combined_stats.html",
])
def test_mobile_bottom_sheet_popover_and_focus(open_page, path):
    page = open_page(path, viewport={"width": 390, "height": 844})
    page.wait_for_selector(".a-ref", timeout=10000)
    ref = page.locator(".a-ref").first
    ref.scroll_into_view_if_needed()
    ref.click()

    page.wait_for_selector("#ayahPopover.is-sheet", timeout=5000)
    page.wait_for_selector("#popoverBody .popover-ayah-item", timeout=10000)
    page.wait_for_timeout(320)  # allow 240ms slide-up animation to settle

    # Bottom sheet stays 100% inside the 390x844 viewport with backdrop scrim & aria-modal
    box = page.locator("#ayahPopover").bounding_box()
    assert box is not None
    assert box["x"] >= -1 and box["x"] + box["width"] <= 391
    assert box["y"] >= 0 and box["y"] + box["height"] <= 845
    assert page.locator(".popover-backdrop.is-open").count() == 1
    assert page.locator("#ayahPopover").get_attribute("aria-modal") == "true"

    # Focus moved into the sheet close button, and Escape closes + restores focus to trigger
    assert page.evaluate("document.activeElement && document.activeElement.classList.contains('popover-close')")
    page.keyboard.press("Escape")
    assert not page.locator("#ayahPopover").is_visible()
    assert page.locator(".popover-backdrop.is-open").count() == 0
    assert page.evaluate("document.activeElement && document.activeElement.classList.contains('a-ref')")
    assert page.errors == []


@pytest.mark.parametrize("path", [
    "fahras_book.html",
    "fahras_book_en.html",
    "mujam_book.html?page=3",
    "mujam_book_en.html?page=3",
])
def test_mobile_book_reader_layout_and_targets(open_page, path):
    page = open_page(path, viewport={"width": 390, "height": 844})
    page.wait_for_selector(".mobile-book-bar", timeout=5000)
    # Pinned top chrome <= 112px
    pinned = page.evaluate("""() => {
      const nav = document.querySelector('.global-nav');
      const sub = document.querySelector('.book-subnav, .controls-bar');
      return (nav ? nav.getBoundingClientRect().height : 0) + (sub ? sub.getBoundingClientRect().height : 0);
    }""")
    assert pinned <= 112, f"{path}: pinned top chrome is {pinned}px > 112px"
    # Single-page mode enabled by default on phones
    assert page.evaluate("document.body.classList.contains('single-page-mode')")
    # Touch target on Ayah numbers >= 32px tall
    ref_h = page.locator("section.active-single .a-ref").first.bounding_box()["height"]
    assert ref_h >= 32, f"{path}: .a-ref height {ref_h}px < 32px"
    assert page.locator(".mobile-book-bar").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.errors == []


@pytest.mark.parametrize("path", [
    "stats.html",
    "mujam_stats.html",
    "combined_stats.html",
])
def test_mobile_stats_layout_and_filter_drawer(open_page, path):
    page = open_page(path, viewport={"width": 390, "height": 844})
    page.wait_for_selector(".dist-bar-col", timeout=10000)
    assert page.locator(".mobile-filter-toggle").is_visible()
    # Horizontal distribution bar: width should be wider than height on phones
    bar_box = page.locator(".dist-bar-col").first.bounding_box()
    assert bar_box["width"] > 200, f"{path}: expected horizontal dist row, got width={bar_box['width']}"
    # Filter toggle reveals toolbar-grid
    page.click(".mobile-filter-toggle")
    assert page.locator(".toolbar-grid.mobile-open").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.errors == []


@pytest.mark.parametrize("path,expected_font", [
    ("index.html", "Cairo"),
    ("index_en.html", "Inter"),
])
def test_self_hosted_fonts_load_without_external_requests(browser, base_url, path, expected_font):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    external_font_reqs = []
    page.on("request", lambda r: external_font_reqs.append(r.url)
            if ("fonts.googleapis.com" in r.url or "fonts.gstatic.com" in r.url) else None)
    page.goto(base_url + path, wait_until="networkidle")
    loaded = page.evaluate("""async () => {
      await document.fonts.ready;
      return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/['"]/g, ''));
    }""")
    ctx.close()
    assert external_font_reqs == [], f"{path}: unexpected external font requests: {external_font_reqs}"
    assert expected_font in loaded, f"{path}: expected self-hosted {expected_font} in loaded fonts {loaded}"


def test_dark_mode_toggle_persistence_and_cream_book_pages(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, color_scheme="light")
    page = ctx.new_page()
    page.goto(base_url + "index.html", wait_until="load")
    page.wait_for_selector("#themeToggleBtn", timeout=5000)
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"

    # Toggle to dark mode and verify persistence across navigation
    page.click("#themeToggleBtn")
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
    assert page.evaluate("localStorage.getItem('qsi_theme')") == "dark"
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(11, 18, 32)"

    # Navigate to Book 2 and Book 1: desk stays dark while printed book leaf remains warm cream
    for book_path, sheet_sel in [
        ("mujam_book.html", "section.book-page"),
        ("fahras_book.html", "#bookPages > section"),
    ]:
        page.goto(base_url + book_path, wait_until="load")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(11, 18, 32)"
        rgb = page.evaluate("""(sel) => {
          const el = document.querySelector(sel);
          const m = getComputedStyle(el).backgroundColor.match(/\\d+/g);
          return m ? m.map(Number) : [0, 0, 0];
        }""", sheet_sel)
        assert min(rgb) >= 195, f"{book_path}: expected recognisable warm cream paper in dark mode, got rgb{tuple(rgb)}"

    # Toggle back to light mode
    page.click("#themeToggleBtn")
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
    ctx.close()


def test_dark_mode_follows_prefers_color_scheme(browser, base_url):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
    page = ctx.new_page()
    page.goto(base_url + "combined_stats.html", wait_until="load")
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(11, 18, 32)"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    ctx.close()


@pytest.mark.parametrize("path", ["reports/mujam_errata.html", "reports/mujam_audit.html"])
def test_book2_reports_follow_site_theme_and_fit_phones(browser, base_url, path):
    """Review 2 (R3): the Book 2 reports use the shared theme and do not pin a tall header on phones."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base_url + path, wait_until="load")
    assert errors == []
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
    assert page.evaluate("getComputedStyle(document.querySelector('.topbar')).position") == "static"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # The page's own toggle switches the shared theme and saves it under the site's key
    page.click("#themeToggle")
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
    assert page.evaluate("localStorage.getItem('qsi_theme')") == "light"
    assert page.evaluate("[...document.images].every(i => i.loading === 'lazy' || i.src.startsWith('data:'))")
    ctx.close()


def test_combined_index_candidates_report_mobile_and_filters(browser, base_url):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base_url + "reports/combined_index_candidates.html", wait_until="load")
    assert errors == []
    assert page.locator("h1").count() == 1
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#caseFilters .case-btn[data-filter='same_title_conflict']")
    visible_conflicts = page.locator("#candList .cand-card[data-case='same_title_conflict']:visible").count()
    visible_other = page.locator("#candList .cand-card[data-case='same_title_high_agreement']:visible").count()
    assert visible_conflicts >= 70 and visible_other == 0
    ctx.close()
