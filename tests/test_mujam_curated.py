"""Verification tests for the curated معجم مواضيع القرآن الكريم dataset."""

import json
from pathlib import Path
from src.quran_metadata import SURAHS, TOTAL_AYAHS_HAFFS_KUFI, TOTAL_SURAHS

CURATED_PATH = Path("data/mujam_curated.json")
RAW_SURAH_KEY = "su" + "ra"


def _load_curated():
    assert CURATED_PATH.exists(), "mujam_curated.json must be built before running tests"
    return json.loads(CURATED_PATH.read_text(encoding="utf-8"))


def test_marqoom_schema_and_zero_unflagged_invalids():
    doc = _load_curated()
    meta = doc["metadata"]
    assert meta["riwayah"] == "hafs_an_asim"
    assert meta["total_surahs"] == TOTAL_SURAHS
    assert meta["total_ayahs"] == TOTAL_AYAHS_HAFFS_KUFI

    unflagged_invalid = []
    surahs_seen = set()
    for t in doc["topics"]:
        assert "review" not in t, f"Unresolved review flag on {t['id']}"
        for r in t["refs"]:
            assert RAW_SURAH_KEY not in r, f"Non-Marqoom surah key found in {t['id']}"
            s = r["surah_number"]
            a1, a2 = r["ayah_from"], r["ayah_to"]
            max_a = int(SURAHS[s]["total_ayahs"]) if s in SURAHS else 0
            is_valid = (s in SURAHS) and (1 <= a1 <= max_a) and (1 <= a2 <= max_a) and (a1 <= a2)
            assert r["valid"] is is_valid, f"Validity mismatch in {t['id']}: {r}"
            if is_valid:
                surahs_seen.add(s)
            else:
                if not r.get("is_erratum"):
                    unflagged_invalid.append((t["id"], r))

    assert not unflagged_invalid, f"Unflagged invalid refs found: {unflagged_invalid}"
    assert len(surahs_seen) == TOTAL_SURAHS


def test_all_page_30_and_t0838_ocr_fixes_applied():
    doc = _load_curated()
    by_id = {t["id"]: t for t in doc["topics"]}

    # t0838: 74:27 & 76:23-26 restored; 75:676 and misassigned 75:23-26 gone
    r838 = {(r["surah_number"], r["ayah_from"], r["ayah_to"]) for r in by_id["t0838"]["refs"]}
    assert (74, 27, 27) in r838
    assert (76, 23, 26) in r838
    assert (75, 676, 676) not in r838
    assert (75, 23, 26) not in r838

    # t0843: all 6 page-30 OCR/parser fixes verified
    r843 = {(r["surah_number"], r["ayah_from"], r["ayah_to"]) for r in by_id["t0843"]["refs"]}
    assert (7, 175, 179) in r843
    assert (8, 55, 59) in r843
    assert (8, 5, 59) not in r843
    for tup in [(9, 42, 71), (9, 73, 90), (9, 102, 110), (9, 113, 113), (9, 114, 114), (9, 125, 129)]:
        assert tup in r843
    assert not any(r["surah_number"] == 71 for r in by_id["t0843"]["refs"])
    for tup in [(13, 14, 19), (13, 26, 34), (13, 36, 43)]:
        assert tup in r843
    assert (19, 26, 34) not in r843
    assert (19, 36, 43) not in r843
    assert (28, 51, 75) in r843
    assert (27, 28, 28) not in r843
    assert (27, 51, 75) not in r843
    for tup in [(40, 4, 6), (40, 18, 22), (40, 66, 68), (40, 79, 85)]:
        assert tup in r843
    assert (39, 0, 0) not in r843
    assert (39, 79, 85) not in r843


def test_printed_book_errata_preserved_with_reviewer_notes():
    doc = _load_curated()
    by_id = {t["id"]: t for t in doc["topics"]}
    meta = doc["metadata"]

    assert len(meta["extraction_fixes"]) == 12
    assert len(meta["confirmed_source_misprints"]) == 30
    assert len(meta["verified_clean_topics"]) == 12

    # t0201 preserves 119:3 with erratum notation -> 110:3
    r201 = [r for r in by_id["t0201"]["refs"] if r["surah_number"] == 119 and r["ayah_from"] == 3]
    assert len(r201) == 1 and r201[0]["is_erratum"] is True and r201[0]["suggested_ref"] == "110:3"

    # t0211 includes maintainer's 15:50 note
    assert any("15:50" in n["suggested_ref"] or "50" in n["note_ar"] for n in by_id["t0211"]["errata_notes"])

    # t0546 preserves printed title 'هديوية' verbatim and documents title typo
    assert "هديوية" in by_id["t0546"]["title"]
    assert any("هديوية" in n["note_ar"] for n in by_id["t0546"]["errata_notes"])

    # t0843 preserves printed range 3:76-180 with erratum notation -> 3:176-180
    r843_3 = [r for r in by_id["t0843"]["refs"] if r["surah_number"] == 3 and r["ayah_from"] == 76 and r["ayah_to"] == 180]
    assert len(r843_3) == 1 and r843_3[0]["is_erratum"] is True and r843_3[0]["suggested_ref"] == "3:176-180"


def test_curated_markdown_and_book_html_complete():
    from html.parser import HTMLParser
    import re

    md_path = Path("data/mujam_curated.md")
    html_path = Path("mujam_book.html")
    assert md_path.exists() and html_path.exists()

    md = md_path.read_text(encoding="utf-8")
    assert "الدكتور علي أبو الخير" in md
    assert "الباب الأول" in md and "الباب الرابع عشر" in md
    assert "ملحق أ: سجل الاستدراكات والأخطاء المطبعية المؤكدة في الأصل (30 موضوعاً)" in md
    assert "ملحق ب: سجل تصحيحات القراءة الآلية (12 موضوعاً)" in md
    assert "ضرورة هديوية" in md

    html_text = html_path.read_text(encoding="utf-8")
    # Balanced HTML tags
    void_tags = {"meta", "link", "br", "hr", "input", "img"}
    stack, errors = [], []

    class TagChecker(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in void_tags:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in void_tags:
                return
            if not stack or stack[-1] != tag:
                errors.append(tag)
            else:
                stack.pop()

    TagChecker().feed(html_text)
    assert not stack and not errors, f"HTML errors: unclosed={stack}, mismatched={errors}"

    # All 31 pages (Preface p.2 + content pp.3..32)
    pages_found = [int(m) for m in re.findall(r'<section class="book-page[^"]*" data-page="(\d+)"', html_text)]
    assert pages_found == list(range(2, 33))

    # Interactive Ayah refs, errata badges, and embedded cross-topic reverse index
    assert 'class="a-ref"' in html_text
    assert 'class="a-ref a-erratum"' in html_text
    assert 'data-s="119" data-from="3" data-to="3" data-tid="t0201"' in html_text
    assert 'data-s="52" data-from="62" data-to="62" data-tid="t0288"' in html_text
    assert "const MUJAM_AYAH_TOPICS =" in html_text
    assert "const MUJAM_TOPICS_META =" in html_text

    # Exact column/page alignment: all 41 continuations rendered, exact 10,585 a-ref spans conserved, 0 empty columns
    assert html_text.count('class="continuation-block"') == 41
    assert len(re.findall(r'class="a-ref(?: a-erratum)?"', html_text)) == 10585
    assert '<div class="col-left"></div>' not in html_text
    assert '<div class="col-right"></div>' not in html_text
    assert 'href="mujam_stats.html"' in html_text


def test_mujam_statistics_json_and_sqlite_parity():
    from src.db import BOOK_2_ID, get_ayah_tag_summary, get_connection, get_untagged_ayahs

    stats_path = Path("data/mujam_ayah_statistics.json")
    assert stats_path.exists(), "mujam_ayah_statistics.json must be built before running tests"
    data = json.loads(stats_path.read_text(encoding="utf-8"))

    assert data["schema"] == "quranic-ayah-statistics-v1"
    assert data["book_id"] == BOOK_2_ID
    assert data["riwayah"] == "hafs_an_asim"
    assert data["metadata"]["kufi_total_ayahs"] == TOTAL_AYAHS_HAFFS_KUFI
    assert data["metadata"]["total_surahs"] == TOTAL_SURAHS

    summary = data["summary"]
    assert summary["total_ayahs"] == 6236
    assert summary["tagged_ayahs"] == 6187
    assert summary["untagged_ayahs"] == 49
    assert summary["coverage_pct"] == 99.21
    assert summary["total_tag_mappings"] == 17676
    assert summary["single_citation_mappings"] + summary["range_citation_mappings"] == 17676
    assert summary["total_unique_topics_citing_ayahs"] == 744
    assert summary == get_ayah_tag_summary(book_id=BOOK_2_ID)

    # Top Ayah & Top Cross-Bab Ayah
    assert data["top_ayahs"][0]["key"] == "2:177"
    assert data["top_ayahs"][0]["tag_count"] == 17
    assert data["top_ayahs"][0]["major_topic_count"] == 8
    assert data["top_cross_major_ayahs"][0]["key"] == "2:177"

    # Continuous distribution summing to 6,236
    dist = data["distribution"]
    assert [d["tag_count"] for d in dist] == list(range(0, summary["max_tags_on_single_ayah"] + 1))
    assert sum(d["ayah_count"] for d in dist) == 6236
    assert dist[0]["ayah_count"] == 49

    # 114 Surahs (106 with 100% coverage) & 14 Abwab
    surahs = data["surah_stats"]
    assert len(surahs) == 114
    assert sum(s["tagged_ayahs"] for s in surahs) == 6187
    assert sum(s["untagged_ayahs"] for s in surahs) == 49
    assert sum(1 for s in surahs if s["untagged_ayahs"] == 0) == 106
    assert len(data["major_topic_stats"]) == 14

    # Untagged parity with SQLite
    db_untagged = [f"{r['surah_number']}:{r['ayah_number']}" for r in get_untagged_ayahs(book_id=BOOK_2_ID)]
    assert data["untagged_ayahs"] == db_untagged

    # Standalone Book 2 statistics only (no Book 1 metrics mixed in)
    assert "comparison_with_book_1" not in data

    # Unique disambiguated labels across all 744 citing topics
    labels = [t["label"] for t in data["topics"].values()]
    assert len(labels) == 744
    assert len(labels) == len(set(labels)), "Duplicate labels found in mujam_ayah_statistics.json"

    # Per-Ayah exact parity with SQLite v_ayah_topic_stats_by_book (book_2)
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT surah_number, ayah_number, tag_count, major_topic_count,
                   single_tag_count, range_tag_count
            FROM v_ayah_topic_stats_by_book
            WHERE book_id = 'book_2'
        """).fetchall()
    finally:
        conn.close()
    assert len(rows) == 6236
    ayahs = data["ayahs"]
    for r in rows:
        key = f"{r['surah_number']}:{r['ayah_number']}"
        if r["tag_count"] == 0:
            assert key not in ayahs
        else:
            rec = ayahs[key]
            assert len(rec["t"]) == r["tag_count"]
            assert rec["m"] == r["major_topic_count"]
            assert rec["s"] == r["single_tag_count"]
            assert rec["r"] == r["range_tag_count"]


def test_mujam_stats_html_well_formed_and_wired():
    from html.parser import HTMLParser

    stats_html_path = Path("mujam_stats.html")
    assert stats_html_path.exists()
    html_text = stats_html_path.read_text(encoding="utf-8")

    void_tags = {"meta", "link", "br", "hr", "input", "img"}
    stack, errors = [], []

    class TagChecker(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in void_tags:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in void_tags:
                return
            if not stack or stack[-1] != tag:
                errors.append(tag)
            else:
                stack.pop()

    TagChecker().feed(html_text)
    assert not stack and not errors, f"HTML errors in mujam_stats.html: unclosed={stack}, mismatched={errors}"

    for expected in [
        'data/mujam_ayah_statistics.json',
        'data/quran_text_hafs.json',
        'assets/quran-meta.js',
        'assets/topic-labels.js',
        'assets/ayah-popover.js',
        'assets/stats.js',
        'href="mujam_book.html"',
        'href="reports/mujam_errata.html"',
        'href="developers.html"',
        'href="stats.html"',
        'href="combined_stats.html"',
        'class="stats-switcher-bar"',
        'id="distributionChart"',
        'id="majorTopicBars"',
        'id="surahStatsTable"',
    ]:
        assert expected in html_text, f"Missing expected wiring in mujam_stats.html: {expected}"
    assert 'id="crossBookSection"' not in html_text


def test_combined_statistics_json_and_switcher_tabs():
    from html.parser import HTMLParser
    from src.db import get_combined_coverage_summary

    comb_json_path = Path("data/combined_ayah_statistics.json")
    assert comb_json_path.exists(), "data/combined_ayah_statistics.json must exist"
    data = json.loads(comb_json_path.read_text(encoding="utf-8"))
    cov = get_combined_coverage_summary()

    assert data["schema"] == "quranic-combined-ayah-statistics-v1"
    assert data["riwayah"] == "hafs_an_asim"
    assert data["summary"] == cov["combined"]
    assert data["overlap"] == cov["overlap"]
    assert data["untagged_ayahs"] == ["4:67", "5:113", "34:20", "38:46", "38:47", "38:48"]
    assert len(data["books"]) == 2
    assert len(data["major_topic_stats"]) == 29
    assert len(data["surah_stats"]) == 114
    assert sum(1 for s in data["surah_stats"] if s["untagged_ayahs"] == 0) == 110
    assert data["top_ayahs"][0]["key"] == "2:177"
    assert data["top_ayahs"][0]["tag_count"] == 40
    assert data["top_ayahs"][0]["book_count"] == 2
    assert sum(d["ayah_count"] for d in data["distribution"]) == 6236

    # combined_stats.html well-formedness
    comb_html_path = Path("combined_stats.html")
    assert comb_html_path.exists()
    html_text = comb_html_path.read_text(encoding="utf-8")
    void_tags = {"meta", "link", "br", "hr", "input", "img"}
    stack, errors = [], []

    class TagChecker(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in void_tags:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in void_tags:
                return
            if not stack or stack[-1] != tag:
                errors.append(tag)
            else:
                stack.pop()

    TagChecker().feed(html_text)
    assert not stack and not errors, f"HTML errors in combined_stats.html: unclosed={stack}, mismatched={errors}"

    # Verify the 3-tab statistics switcher bar is present across all Arabic & English statistics pages
    for page_path, expected_links in [
        ("stats.html", ['href="stats.html"', 'href="mujam_stats.html"', 'href="combined_stats.html"']),
        ("stats_en.html", ['href="stats_en.html"', 'href="mujam_stats_en.html"', 'href="combined_stats_en.html"']),
        ("mujam_stats.html", ['href="stats.html"', 'href="mujam_stats.html"', 'href="combined_stats.html"']),
        ("mujam_stats_en.html", ['href="stats_en.html"', 'href="mujam_stats_en.html"', 'href="combined_stats_en.html"']),
        ("combined_stats.html", ['href="stats.html"', 'href="mujam_stats.html"', 'href="combined_stats.html"']),
        ("combined_stats_en.html", ['href="stats_en.html"', 'href="mujam_stats_en.html"', 'href="combined_stats_en.html"']),
    ]:
        txt = Path(page_path).read_text(encoding="utf-8")
        assert 'class="stats-switcher-bar"' in txt, f"Missing switcher bar in {page_path}"
        for lnk in expected_links:
            assert lnk in txt, f"Missing tab link {lnk} in {page_path}"

    # Verify well-formedness & hreflang parity on the Phase 2b & Phase 3 bilingual pages
    for ar_p, en_p in [
        ("mujam_book.html", "mujam_book_en.html"),
        ("mujam_stats.html", "mujam_stats_en.html"),
        ("combined_stats.html", "combined_stats_en.html"),
        ("developers.html", "developers_en.html"),
    ]:
        ar_txt = Path(ar_p).read_text(encoding="utf-8")
        en_txt = Path(en_p).read_text(encoding="utf-8")
        assert f'href="{en_p}"' in ar_txt, f"Missing English switcher in {ar_p}"
        assert f'href="{ar_p}"' in en_txt, f"Missing Arabic switcher in {en_p}"
        assert 'hreflang="en"' in ar_txt and 'hreflang="ar"' in en_txt
        assert 'href="assets/site.css"' in ar_txt and 'href="assets/site.css"' in en_txt
        for p_name, txt in [(ar_p, ar_txt), (en_p, en_txt)]:
            stack.clear()
            errors.clear()
            TagChecker().feed(txt)
            assert not stack and not errors, f"HTML errors in {p_name}: unclosed={stack}, mismatched={errors}"

