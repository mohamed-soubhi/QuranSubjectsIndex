"""Tests for scripts/build_site.py, the builder of the deployed GitHub Pages site."""

import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build_site  # noqa: E402

SITE_BASE_URL = "https://mohamed-soubhi.github.io/QuranSubjectsIndex/"
VERSION = "test1234"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("build") / "_site"
    summary = build_site.build(str(out_dir), VERSION)
    files = []
    for dirpath, _dirnames, filenames in os.walk(out_dir):
        for name in filenames:
            files.append(os.path.relpath(os.path.join(dirpath, name), out_dir).replace(os.sep, "/"))
    return {"dir": str(out_dir), "files": set(files), "summary": summary}


def test_every_sitemap_url_is_in_the_site(site):
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
        urls = re.findall(r"<loc>([^<]+)</loc>", f.read())
    assert urls, "sitemap.xml lists no URLs"
    for url in urls:
        assert url.startswith(SITE_BASE_URL), url
        rel = url[len(SITE_BASE_URL):] or "index.html"
        assert rel in site["files"], f"{rel} is in sitemap.xml but not in the built site"


def test_site_contains_the_public_pages(site):
    for page in ["index.html", "index_en.html", "fahras_book.html", "fahras_book_en.html",
                 "book.html", "book_en.html", "mujam_book.html", "mujam_book_en.html",
                 "stats.html", "stats_en.html", "mujam_stats.html", "mujam_stats_en.html",
                 "combined_stats.html", "combined_stats_en.html",
                 "developers.html", "developers_en.html", "assets/site.css",
                 "report.html", "report_en.html",
                 "BOOK_27464_1.pdf", "mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf",
                 "reports/mujam_errata.html", "reports/mujam_audit.html", "reports/COMPARISON_REPORT.md", "404.html",
                 "data/quran_topics.json", "data/mujam_curated.json", "data/mujam_ayah_statistics.json",
                 "data/combined_ayah_statistics.json"]:
        assert page in site["files"], page


def test_site_leaves_out_workspaces_and_tooling(site):
    excluded_prefixes = ("claude-extraction/", "gemini-extract/", "tests/", "src/", "scripts/", "tools/", "docs/",
                         ".github/", "mujam_mawadi_alquran/AGY-extract/", "mujam_mawadi_alquran/CLAUDE-extract/",
                         "data/cache/")
    for rel in site["files"]:
        assert not rel.startswith(excluded_prefixes), f"{rel} should not be published"
        assert not rel.endswith((".py", ".pyc")), f"{rel} should not be published"
    for rel in build_site.EXTERNAL_FILES:
        assert rel not in site["files"], f"{rel} should be linked externally, not copied into _site/"


def test_site_stays_small(site):
    # Includes the two small inline-viewable source PDFs (14.3 MB + 5.9 MB) plus site assets (~42 MB total)
    assert site["summary"]["bytes"] < 60 * 1024 * 1024, "the deployed site should stay well under 60 MB"


def test_asset_urls_carry_the_build_version(site):
    unversioned = []
    for rel in site["files"]:
        if not rel.endswith(".html"):
            continue
        with open(os.path.join(site["dir"], rel), encoding="utf-8") as f:
            html = f.read()
        for m in re.finditer(r"""(?:src|href)=["'](?:\.\./)*assets/[^"']+\.(?:js|css)([^"']*)["']""", html):
            if m.group(1) != f"?v={VERSION}":
                unversioned.append(f"{rel}: {m.group(0)}")
    assert not unversioned, "asset URLs without the build version:\n" + "\n".join(unversioned)


def test_lfs_downloads_use_releases_and_small_pdfs_stay_inline(site):
    # G1: LFS assets must link to GitHub Releases (/releases/latest/download/...), never /raw/main/ (LFS bandwidth)
    for page in ("mujam_book.html", "mujam_book_en.html", "developers.html", "developers_en.html"):
        with open(os.path.join(site["dir"], page), encoding="utf-8") as f:
            html = f.read()
        assert 'href="mujam_mawadi_alquran/muallim-tajwid.pdf"' not in html
        assert "/raw/main/mujam_mawadi_alquran/muallim-tajwid.pdf" not in html
        assert f'{build_site.GITHUB_REPO_URL}/releases/latest/download/muallim-tajwid.pdf' in html

    for page in ("developers.html", "developers_en.html", "index.html", "index_en.html"):
        with open(os.path.join(site["dir"], page), encoding="utf-8") as f:
            html = f.read()
        assert 'href="data/quran_topics.db"' not in html
        assert "/raw/main/data/quran_topics.db" not in html
        assert "/raw/main/data/quran_topics_with_ayahs.json" not in html
        assert f'{build_site.GITHUB_REPO_URL}/releases/latest/download/quran_topics.db' in html
        # G2: Small Book 1 PDF stays local on GitHub Pages so browsers open it inline
        assert 'href="BOOK_27464_1.pdf"' in html


def test_missing_external_file_fails_build(monkeypatch):
    # G5: verify_external_files_exist() fails fast if an EXTERNAL_FILES entry is renamed or deleted
    monkeypatch.setattr(build_site, "EXTERNAL_FILES", build_site.EXTERNAL_FILES | {"data/does_not_exist.json"})
    with pytest.raises(FileNotFoundError, match="does_not_exist.json"):
        build_site.verify_external_files_exist()


def test_rewrite_html_replaces_an_old_version_and_keeps_other_links():
    html = ('<script src="assets/stats.js?v=2.0.3"></script>'
            '<link href="../assets/site.css" rel="stylesheet">'
            '<a href="assets-guide.html">x</a>')
    out = build_site.rewrite_html(html, "mujam_mawadi_alquran/page.html", "abc")
    assert 'src="assets/stats.js?v=abc"' in out
    assert 'href="../assets/site.css?v=abc"' in out
    assert 'href="assets-guide.html"' in out


def test_broken_local_links_fail_the_build(tmp_path):
    page = tmp_path / "page.html"
    page.write_text('<a href="missing.html">x</a><a href="https://example.org/a.html">y</a>', encoding="utf-8")
    assert build_site.find_broken_refs(str(tmp_path)) == [("page.html", "missing.html")]


def test_site_uses_self_hosted_fonts_and_theme_js(site):
    expected_assets = [
        "assets/theme.js",
        "assets/fonts/amiri-arabic-400.woff2",
        "assets/fonts/amiri-arabic-700.woff2",
        "assets/fonts/cairo-arabic-400-900.woff2",
        "assets/fonts/inter-latin-400-900.woff2",
    ]
    for asset in expected_assets:
        assert asset in site["files"], f"Missing self-hosted Phase 5 asset: {asset}"

    external_font_pages = []
    for rel in site["files"]:
        if not rel.endswith(".html") or rel.startswith("reports/"):
            continue
        with open(os.path.join(site["dir"], rel), encoding="utf-8") as f:
            html = f.read()
        if "fonts.googleapis.com" in html or "fonts.gstatic.com" in html:
            external_font_pages.append(rel)
    assert external_font_pages == [], f"External Google Fonts links still present in: {external_font_pages}"
