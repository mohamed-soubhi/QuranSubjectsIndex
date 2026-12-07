"""Tests for Phase 7 Stage 7a topic matching and candidates report (الفهرس المجمع)."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.combined_index import match_topics  # noqa: E402


def test_normalize_topic_title_strips_book1_and_book2_prefixes():
    _, bare_b1, _ = match_topics.normalize_topic_title("(١)- توحيد الله تعالى:")
    _, bare_b2, _ = match_topics.normalize_topic_title("١ ـ توحيد الله تعالى")
    assert bare_b1 == bare_b2 == "توحيد الله تعالي"

    _, bare_let, _ = match_topics.normalize_topic_title("ب ـ له الأسماء الحسنى")
    assert bare_let == "له اسماء حسني"

    _, bare_num, _ = match_topics.normalize_topic_title("٨ ـ ذو انتقام")
    _, bare_plain, _ = match_topics.normalize_topic_title("ذو انتقام:")
    assert bare_num == bare_plain == "ذو انتقام"


def test_stage_7a_candidates_account_for_every_citing_topic():
    report = match_topics.compute_candidates()
    s = report["summary"]
    cc = s["case_counts"]

    # Source book citing counts remain unchanged
    assert s["book_1_topics_total"] == 1292
    assert s["book_1_topics_citing"] == 1126
    assert s["book_2_topics_total"] == 868
    assert s["book_2_topics_citing"] == 744

    # Reproduce §2 overlap scale
    assert s["exact_title_matches_b2_topics"] >= 400
    assert cc["same_title_high_agreement"] >= 230
    assert cc["same_title_conflict"] >= 70
    assert len(report["bab_to_major_mapping"]) == 14

    # Every citing topic in both books must appear either in a candidate case or in single_book_only
    seen_b1 = {t["source_topic_id"] for t in report["single_book_only"]["book_1"]}
    seen_b2 = {t["source_topic_id"] for t in report["single_book_only"]["book_2"]}
    for pairs in report["cases"].values():
        for pair in pairs:
            seen_b1.add(pair["book_1"]["source_topic_id"])
            seen_b2.add(pair["book_2"]["source_topic_id"])

    assert len(seen_b1) == 1126, f"Expected all 1,126 Book 1 citing topics accounted for, got {len(seen_b1)}"
    assert len(seen_b2) == 744, f"Expected all 744 Book 2 citing topics accounted for, got {len(seen_b2)}"


def test_committed_candidates_json_matches_generator():
    committed_path = ROOT / "reports" / "combined_index_candidates.json"
    assert committed_path.is_file(), "reports/combined_index_candidates.json must be committed"
    committed = json.loads(committed_path.read_text(encoding="utf-8"))
    fresh = match_topics.compute_candidates()
    assert committed == fresh, "reports/combined_index_candidates.json drifted from match_topics.py"


def test_committed_candidates_html_exists_and_uses_shared_theme():
    html_path = ROOT / "reports" / "combined_index_candidates.html"
    assert html_path.is_file(), "reports/combined_index_candidates.html must exist"
    html = html_path.read_text(encoding="utf-8")
    assert "../assets/site.css" in html
    assert "../assets/theme.js" in html
    assert "<h1>" in html
    assert "data-case='same_title_conflict'" in html


def test_combined_stats_json_includes_verified_indicators_and_stays_decoupled():
    stats = json.loads((ROOT / "data" / "combined_ayah_statistics.json").read_text(encoding="utf-8"))
    qi = stats.get("quality_indicators")
    assert isinstance(qi, dict), "combined_ayah_statistics.json must include quality_indicators"
    assert qi["dual_book_ayah_corroboration"]["ayahs"] == 5491
    assert qi["citation_granularity"]["combined_single"] == 21224
    assert qi["citation_granularity"]["combined_range"] == 14973
    # G3: Unreviewed Stage 7a candidate counts must NOT appear in combined_ayah_statistics.json
    assert "cross_book_topic_agreement" not in qi
    # G3: Errata and OCR fix counts must match live SQLite DB tables (not hardcoded)
    import sqlite3
    conn = sqlite3.connect(str(ROOT / "data" / "quran_topics.db"))
    try:
        db_errata = conn.execute("SELECT COUNT(*) FROM errata").fetchone()[0]
        db_fixes = conn.execute("SELECT COUNT(*) FROM extraction_fixes").fetchone()[0]
    finally:
        conn.close()
    assert qi["editorial_transparency"]["documented_errata"] == db_errata
    assert qi["editorial_transparency"]["audited_ocr_fixes"] == db_fixes
    # G4: Statistics exporter must not import the Phase 7a topic matcher
    exporter_src = (ROOT / "scripts" / "export_combined_statistics.py").read_text(encoding="utf-8")
    assert "match_topics" not in exporter_src
