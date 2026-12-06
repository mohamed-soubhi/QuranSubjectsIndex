"""Tests for the SQLite database build, schema constraints, and query functions."""

import json
import os
import sqlite3
import pytest
from src.arabic import normalize_arabic, rasm_uthmani_search_text
from src.db import (
    DEFAULT_DB_PATH,
    BOOK_1_ID,
    BOOK_2_ID,
    get_connection,
    get_books,
    get_errata,
    get_extraction_fixes,
    get_combined_coverage_summary,
    get_ayah_tag_summary,
    get_top_tagged_ayahs,
    get_untagged_ayahs,
    search_topics,
    get_topic_by_id,
    get_topics_by_ayah,
    get_topic_ayah_texts,
    search_topic_ayahs,
    get_database_stats,
)


def test_db_file_exists():
    assert os.path.exists(DEFAULT_DB_PATH), "Database file data/quran_topics.db must exist."
    assert os.path.getsize(DEFAULT_DB_PATH) > 1024 * 1024, "Database file must be at least 1MB."


def test_db_integrity_and_foreign_keys():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("PRAGMA integrity_check;")
    assert cursor.fetchone()[0] == "ok", "Database integrity check must return 'ok'."

    cursor.execute("PRAGMA foreign_key_check;")
    assert cursor.fetchall() == [], "Database must have zero foreign key violations."

    conn.close()


def test_db_row_counts():
    # Combined multi-book database counts
    stats = get_database_stats()
    assert stats["books"] == 2, "Must contain both Book 1 and Book 2."
    assert stats["surahs"] == 114, "Must contain all 114 Surahs."
    assert stats["ayahs"] == 6236, "Must contain all 6236 Ayahs (Hafs 'an 'Asim)."
    assert stats["topics"] == 2160, "Must contain 1292 (Book 1) + 868 (Book 2) = 2160 topics."
    assert stats["topic_references"] == 13878
    assert stats["reference_ayahs"] == 23280
    assert stats["topic_ayahs"] == 36197
    assert stats["errata"] == 31, "Must contain 1 (Book 1) + 30 (Book 2) confirmed printed errata."
    assert stats["extraction_fixes"] == 12, "Must contain all 12 visually verified Book 2 OCR/parser fixes."

    # Book 1 exact historical contract
    b1 = get_database_stats(book_id=BOOK_1_ID)
    assert b1["topics"] == 1292, "Book 1 must contain all 1292 extracted topics."
    assert b1["topic_references"] == 7918, "Book 1 must contain 7918 Surah reference groups."
    assert b1["reference_ayahs"] == 12696, "Book 1 must contain 12696 Ayah citation entries."
    assert b1["topic_ayahs"] == 18521, "Book 1 must contain 18521 individual topic-Ayah text mappings."
    assert b1["errata"] == 1
    assert b1["extraction_fixes"] == 0

    # Book 2 exact curated contract
    b2 = get_database_stats(book_id=BOOK_2_ID)
    assert b2["topics"] == 868, "Book 2 must contain all 868 curated topic nodes."
    assert b2["reference_ayahs"] == 10584, "Book 2 must contain 10584 valid-Surah citations (119:3 lives in errata)."
    assert b2["topic_ayahs"] == 17676, "Book 2 must contain 17676 deduplicated topic-Ayah text mappings."
    assert b2["errata"] == 30
    assert b2["extraction_fixes"] == 12


def test_topic_ayahs_and_search():
    # Test get_topic_ayah_texts for topic 1
    ayah_texts = get_topic_ayah_texts(1)
    assert isinstance(ayah_texts, list)
    if ayah_texts:
        assert "text_rasmUthmani" in ayah_texts[0]
        assert "ayah_number" in ayah_texts[0]
        assert "surah_number" in ayah_texts[0]

    # Test search_topic_ayahs for "الصلاة"
    results = search_topic_ayahs("الصلاة", limit=20)
    assert len(results) > 0, "Searching for 'الصلاة' in topic_ayahs must return matches."


def test_topic_ayahs_stores_links_only_and_view_restores_full_rows():
    """topic_ayahs keeps ids and range flags; the text, titles and names come from their own
    tables through v_topic_ayahs. Repeating them on every row made the DB 20 MB larger."""
    conn = get_connection()
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(topic_ayahs)")}
        assert cols == {"id", "book_id", "topic_id", "source_topic_id", "reference_id",
                        "surah_number", "ayah_number", "is_range", "range_start", "range_end"}
        view_cols = [r[1] for r in conn.execute("PRAGMA table_info(v_topic_ayahs)")]
        for col in ("text_rasmUthmani", "topic_title", "level", "page_number", "parent_major",
                    "parent_section", "surah_name_ar", "surah_name_en", "topic_title_search"):
            assert col in view_cols, col
        # The view loses no rows: every link joins to its topic, Surah and Ayah.
        assert conn.execute("SELECT COUNT(*) FROM v_topic_ayahs").fetchone()[0] == 36197
        assert conn.execute("SELECT COUNT(*) FROM v_topic_ayahs WHERE text_rasmUthmani = ''").fetchone()[0] == 0
    finally:
        conn.close()
    assert os.path.getsize(DEFAULT_DB_PATH) < 20 * 1024 * 1024, "the DB should stay well under 20 MB"


@pytest.mark.parametrize("query", ["الجنة", "الصلاة", "الصَّلاة", "العالمين", "الرحمن", "آمنوا", "موسى"])
def test_search_topic_ayahs_matches_rasmUthmani_text(query):
    """Standard spelling must match the RasmUthmani ayah text itself, not only topic titles."""
    norm = normalize_arabic(query)
    results = search_topic_ayahs(query, limit=500)
    ayah_hits = [r for r in results if norm not in normalize_arabic(r["topic_title"])]
    assert ayah_hits, f"'{query}' should match ayah text in topics whose title doesn't contain it"
    assert all(norm in rasm_uthmani_search_text(r["text_rasmUthmani"]) for r in ayah_hits)


def test_search_topic_ayahs_treats_like_wildcards_literally():
    assert search_topic_ayahs("%") == []
    assert search_topic_ayahs("_") == []
    assert search_topic_ayahs("   ") == []


def test_quran_topics_with_ayahs_json():
    json_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quran_topics_with_ayahs.json")
    assert os.path.exists(json_path), "quran_topics_with_ayahs.json must exist."
    assert os.path.getsize(json_path) > 10 * 1024 * 1024, "JSON file should be > 10MB."

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "metadata" in data
    assert data["metadata"]["total_topics"] == 1292
    assert data["metadata"]["total_cited_ayah_instances"] == 18521
    assert len(data["topics"]) == 1292

    # Check a topic with references has non-empty ayah texts
    topics_with_refs = [t for t in data["topics"] if t["references"]]
    assert len(topics_with_refs) > 0
    first_with_refs = topics_with_refs[0]
    first_ref = first_with_refs["references"][0]
    assert len(first_ref["ayah_texts"]) > 0
    assert "ayah_number" in first_ref["ayah_texts"][0]
    assert len(first_ref["ayah_texts"][0]["text"]) > 0


def test_search_topics_ranking():
    # Search for "محمد"
    results = search_topics("محمد", limit=30)
    assert len(results) > 0, "Search for 'محمد' must return topics."

    # Direct or section matches should be prioritized
    titles = [r["title"] for r in results]
    assert any("محمد" in t for t in titles), "At least one title should directly contain 'محمد'."
    sections = [r["parent_section"] for r in results if r["parent_section"]]
    assert any("محمد" in s for s in sections), "Parent sections should include Prophet Muhammad ﷺ."


def test_get_topic_by_id_with_ayah_texts():
    conn = get_connection()
    cursor = conn.cursor()
    # Find a topic with references
    cursor.execute("SELECT id FROM topics WHERE id IN (SELECT topic_id FROM topic_references) LIMIT 1;")
    topic_id = cursor.fetchone()[0]
    conn.close()

    topic = get_topic_by_id(topic_id)
    assert topic is not None
    assert "references" in topic
    assert len(topic["references"]) > 0

    first_ref = topic["references"][0]
    assert "surah_number" in first_ref
    assert "surah_name_ar" in first_ref
    assert len(first_ref["ayahs"]) > 0

    first_ayah_entry = first_ref["ayahs"][0]
    assert "texts" in first_ayah_entry
    assert len(first_ayah_entry["texts"]) > 0
    assert "text_rasmUthmani" in first_ayah_entry["texts"][0]
    assert len(first_ayah_entry["texts"][0]["text_rasmUthmani"]) > 0


def test_get_topics_by_ayah():
    # Surah 1, Ayah 1 (Fatihah 1)
    topics_1_1 = get_topics_by_ayah(1, 1)
    assert isinstance(topics_1_1, list)

    # Surah 2, Ayah 255 (Al-Kursi)
    topics_kursi = get_topics_by_ayah(2, 255)
    assert len(topics_kursi) > 0, "Al-Kursi (2:255) must be referenced in topics."

    # Verify that range matching works (e.g. 255 between from_ayah and to_ayah)
    for t in topics_kursi:
        assert t["from_ayah"] <= 255 <= t["to_ayah"]


def test_seo_and_root_reachability_files():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 1. Essential root config files
    assert os.path.exists(os.path.join(root_dir, ".nojekyll")), ".nojekyll must exist for GitHub Pages."
    assert os.path.exists(os.path.join(root_dir, "robots.txt")), "robots.txt must exist."
    assert os.path.exists(os.path.join(root_dir, "sitemap.xml")), "sitemap.xml must exist."
    assert os.path.exists(os.path.join(root_dir, "404.html")), "404.html must exist."
    assert os.path.exists(os.path.join(root_dir, "favicon.svg")), "favicon.svg must exist."
    assert os.path.exists(os.path.join(root_dir, "site.webmanifest")), "site.webmanifest must exist."

    # 2. Validate robots.txt points to sitemap
    with open(os.path.join(root_dir, "robots.txt"), "r", encoding="utf-8") as f:
        robots_content = f.read()
    assert "Sitemap:" in robots_content
    assert "sitemap.xml" in robots_content

    # 3. Validate sitemap.xml structure and URLs
    with open(os.path.join(root_dir, "sitemap.xml"), "r", encoding="utf-8") as f:
        sitemap_content = f.read()
    assert "<urlset" in sitemap_content
    assert "index.html" in sitemap_content or "QuranSubjectsIndex/" in sitemap_content
    assert "book.html" in sitemap_content
    assert "quran_topics_with_ayahs.json" in sitemap_content

    # 4. Validate index.html contains canonical, og, geo, and json-ld
    with open(os.path.join(root_dir, "index.html"), "r", encoding="utf-8") as f:
        index_content = f.read()
    assert 'rel="canonical"' in index_content
    assert 'property="og:title"' in index_content
    assert 'name="geo.region"' in index_content
    assert 'application/ld+json' in index_content
    assert 'schema.org' in index_content


@pytest.mark.parametrize("query", ["الصلاة", "الصلاه", "الصَّلاة"])
def test_search_topics_ignores_spelling_variants(query):
    """Book 1 finds 29 topics for الصلاة; combined across both books finds 55."""
    b1_results = search_topics(query, limit=5000, book_id=BOOK_1_ID)
    assert len(b1_results) == 29
    assert b1_results[0]["rank"] == 1
    assert all(r["book_id"] == BOOK_1_ID for r in b1_results)

    all_results = search_topics(query, limit=5000)
    assert len(all_results) == 55
    assert {r["book_id"] for r in all_results} == {BOOK_1_ID, BOOK_2_ID}


@pytest.mark.parametrize("query", ["2", "سورة 2", "سورة البقرة", "سوره البقره"])
def test_search_topics_finds_surah_citations(query):
    """Book 1 lists 408 topics citing al-Baqarah; combined across both books lists 704."""
    b1_results = search_topics(query, limit=5000, book_id=BOOK_1_ID)
    assert len(b1_results) == 408
    assert all(r["rank"] == 3 and r["matched_surah_number"] == 2 and r["book_id"] == BOOK_1_ID for r in b1_results)

    all_results = search_topics(query, limit=5000)
    assert len(all_results) == 704
    assert all(r["rank"] == 3 and r["matched_surah_number"] == 2 for r in all_results)
    assert {r["book_id"] for r in all_results} == {BOOK_1_ID, BOOK_2_ID}


def test_search_topics_surah_rank_only_as_fallback_for_plain_words():
    # "محمد" is also Surah 47's name, but title matches exist, so no rank 3
    assert {r["rank"] for r in search_topics("محمد", limit=5000)} == {1, 2}


@pytest.mark.parametrize("query", ["200", "0", "%", "_", "  "])
def test_search_topics_rejects_invalid_queries(query):
    assert search_topics(query) == []


def test_get_topic_by_id_keeps_erratum_citation_without_text():
    """Topic 535 cites 77:78, a printing error (Surah 77 has 50 Ayahs)."""
    topic = get_topic_by_id(535)
    entries = [e for ref in topic["references"] if ref["surah_number"] == 77 for e in ref["ayahs"]]
    erratum = [e for e in entries if e["from_ayah"] == 78]
    assert erratum == [{"from_ayah": 78, "to_ayah": 78, "is_range": False, "texts": []}]


def test_get_topic_by_id_missing_topic():
    assert get_topic_by_id(999999) is None


@pytest.mark.parametrize("call", [
    lambda path: search_topics("الصلاة", db_path=path),
    lambda path: search_topic_ayahs("الصلاة", db_path=path),
    lambda path: get_topic_by_id(1, db_path=path),
    lambda path: get_topics_by_ayah(2, 255, db_path=path),
    lambda path: get_topic_ayah_texts(1, db_path=path),
    lambda path: get_database_stats(db_path=path),
    lambda path: get_books(db_path=path),
    lambda path: get_errata(db_path=path),
    lambda path: get_extraction_fixes(db_path=path),
    lambda path: get_combined_coverage_summary(db_path=path),
])
def test_connections_are_closed_when_a_query_fails(monkeypatch, tmp_path, call):
    import src.db as db_module

    opened = []
    real_get_connection = db_module.get_connection

    def tracking_get_connection(db_path=None):
        conn = real_get_connection(db_path)
        opened.append(conn)
        return conn

    monkeypatch.setattr(db_module, "get_connection", tracking_get_connection)
    empty_db = str(tmp_path / "empty.db")  # no tables, so every query raises

    with pytest.raises(sqlite3.OperationalError):
        call(empty_db)

    assert opened, "the function should have opened a connection"
    for conn in opened:
        with pytest.raises(sqlite3.ProgrammingError):  # raised only by a closed connection
            conn.execute("SELECT 1")


FTS_EQUIVALENCE_QUERIES = ["الجنة", "الصلاة", "يوم القيامة", "العالمين", "رسول", "الذين امنوا", "النور", "xyz", 'a"b', "OR AND"]


@pytest.mark.parametrize("query", FTS_EQUIVALENCE_QUERIES)
def test_search_topic_ayahs_fts_matches_like_scan(monkeypatch, query):
    """The trigram FTS path must return exactly what the LIKE scan returns."""
    import src.db as db_module

    indexed = search_topic_ayahs(query, limit=100000)
    monkeypatch.setattr(db_module, "_TRIGRAM_AVAILABLE", False)
    scanned = search_topic_ayahs(query, limit=100000)
    assert indexed == scanned


def test_fts_tables_answer_normalized_queries():
    """The documented way to query the full-text indexes directly."""
    conn = get_connection()
    try:
        ayahs = conn.execute(
            "SELECT a.surah_number, a.ayah_number FROM ayahs_fts f JOIN ayahs a ON a.rowid = f.rowid "
            "WHERE ayahs_fts MATCH ?", ('"' + normalize_arabic("الجنة") + '"',)).fetchall()
        topics = conn.execute(
            "SELECT t.id FROM topics_fts f JOIN topics t ON t.id = f.rowid WHERE topics_fts MATCH ?",
            ('title_search : "' + normalize_arabic("الصلاة") + '"',)).fetchall()
    finally:
        conn.close()
    assert len(ayahs) > 50
    assert len(topics) == len([r for r in search_topics("الصلاة", limit=5000) if r["rank"] == 1])


def test_books_catalog_and_errata_and_fixes():
    books = get_books()
    assert [b["book_id"] for b in books] == [BOOK_1_ID, BOOK_2_ID]
    b1, b2 = books
    assert b1["topic_count"] == 1292
    assert b1["citing_topic_count"] == 1126
    assert b1["unique_ayahs_covered"] == 5534
    assert b1["coverage_pct"] == 88.74
    assert b1["errata_count"] == 1
    assert b1["extraction_fix_count"] == 0

    assert b2["topic_count"] == 868
    assert b2["citing_topic_count"] == 744
    assert b2["unique_ayahs_covered"] == 6187
    assert b2["coverage_pct"] == 99.21
    assert b2["errata_count"] == 30
    assert b2["extraction_fix_count"] == 12

    all_errata = get_errata()
    assert len(all_errata) == 31
    assert len(get_errata(book_id=BOOK_1_ID)) == 1
    assert len(get_errata(book_id=BOOK_2_ID)) == 30
    # Non-existent Surah 119:3 on t0201 is preserved in errata table
    assert any(e["source_topic_id"] == "t0201" and "١١٩" in e["printed"] for e in get_errata(book_id=BOOK_2_ID))

    all_fixes = get_extraction_fixes()
    assert len(all_fixes) == 12
    assert all(f["book_id"] == BOOK_2_ID for f in all_fixes)
    assert any(f["source_topic_id"] == "t0843" for f in all_fixes)


def test_multibook_ayah_lookup_and_combined_coverage():
    kursi_all = get_topics_by_ayah(2, 255)
    assert {r["book_id"] for r in kursi_all} == {BOOK_1_ID, BOOK_2_ID}
    kursi_b1 = get_topics_by_ayah(2, 255, book_id=BOOK_1_ID)
    kursi_b2 = get_topics_by_ayah(2, 255, book_id=BOOK_2_ID)
    assert len(kursi_b1) > 0 and len(kursi_b2) > 0
    assert len(kursi_b1) + len(kursi_b2) == len(kursi_all)

    cov = get_combined_coverage_summary()
    assert cov["book_1"]["tagged_ayahs"] == 5534
    assert cov["book_2"]["tagged_ayahs"] == 6187
    assert cov["combined"]["tagged_ayahs"] == 6230
    assert cov["combined"]["untagged_ayahs"] == 6
    assert cov["combined"]["coverage_pct"] == 99.9
    assert cov["combined"]["total_tag_mappings"] == 36197
    assert cov["overlap"] == {
        "both_books_ayahs": 5491,
        "only_book_1_ayahs": 43,
        "only_book_2_ayahs": 696,
        "neither_book_ayahs": 6,
    }
    assert [f"{a['surah_number']}:{a['ayah_number']}" for a in cov["universally_untagged_ayahs"]] == [
        "4:67", "5:113", "34:20", "38:46", "38:47", "38:48"
    ]
    assert get_untagged_ayahs(book_id="all") == cov["universally_untagged_ayahs"]
    assert len(get_untagged_ayahs(book_id=BOOK_2_ID)) == 49

    top_combined = get_top_tagged_ayahs(limit=5, book_id="all")
    assert top_combined[0]["surah_number"] == 2 and top_combined[0]["ayah_number"] == 177
    assert top_combined[0]["tag_count"] == 40
    assert top_combined[0]["book_count"] == 2
