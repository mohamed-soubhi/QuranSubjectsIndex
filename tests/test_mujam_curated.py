"""Verification tests for the curated معجم مواضيع القرآن الكريم dataset."""

import json
from pathlib import Path
from src.quran_metadata import SURAHS, TOTAL_AYAHS_HAFFS_KUFI, TOTAL_SURAHS

CURATED_PATH = Path("mujam_mawadi_alquran/mujam_curated.json")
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
