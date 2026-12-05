import re
import pytest
from bs4 import BeautifulSoup


@pytest.mark.parametrize("filename", ["fahras_book.html", "fahras_book_en.html"])
def test_book_html_sections_have_page_ids(filename):
    """Every section in book.html and book_en.html must have id='page-N' for direct URL anchors."""
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    soup = BeautifulSoup(content, "html.parser")
    sections = soup.find_all("section", attrs={"data-page": True})
    assert len(sections) == 48, f"Expected 48 page sections in {filename}, found {len(sections)}"

    for sec in sections:
        page_num = sec.get("data-page")
        assert sec.get("id") == f"page-{page_num}", (
            f"Section for page {page_num} in {filename} must have id='page-{page_num}'"
        )


@pytest.mark.parametrize("filename", ["fahras_book.html", "fahras_book_en.html"])
def test_book_pages_load_shared_scripts(filename):
    """The book pages' code lives in assets/ (shared by both languages), in dependency order."""
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    srcs = [s.get("src") for s in BeautifulSoup(content, "html.parser").find_all("script") if s.get("src")]
    assert srcs == [
        "assets/theme.js",
        "assets/quran-meta.js",
        "assets/topic-labels.js",
        "assets/ayah-popover.js",
        "assets/book.js",
    ]
    assert "const POPOVER_TEXT" in content, f"{filename} must define its popover strings"


def test_book_init_page_from_url_prioritizes_target_page():
    """initPageFromUrl must pass pageParam to filterInBook to keep search locked to the target page."""
    with open("assets/book.js", "r", encoding="utf-8") as f:
        content = f.read()

    assert "filterInBook(pageParam)" in content, "initPageFromUrl must pass pageParam to filterInBook"
    assert "function filterInBook(targetPage = null)" in content, "filterInBook must accept targetPage parameter"
    assert "headingMatchIdx" in content, "filterInBook must check headingMatchIdx on target page"
