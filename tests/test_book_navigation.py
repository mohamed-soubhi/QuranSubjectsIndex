import re
import pytest
from bs4 import BeautifulSoup


@pytest.mark.parametrize("filename", ["book.html", "book_en.html"])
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


@pytest.mark.parametrize("filename", ["book.html", "book_en.html"])
def test_book_html_init_page_from_url_prioritizes_target_page(filename):
    """book.html and book_en.html must pass pageParam to filterInBook to keep search locked to target page."""
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    assert "filterInBook(pageParam)" in content, (
        f"{filename} must pass pageParam to filterInBook in initPageFromUrl"
    )
    assert "function filterInBook(targetPage = null)" in content, (
        f"{filename} filterInBook must accept targetPage parameter"
    )
    assert "headingMatchIdx" in content, (
        f"{filename} must check headingMatchIdx on target page"
    )
