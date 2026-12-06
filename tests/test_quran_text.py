"""Tests that the basmalah appears only where it is part of the Hafs 'an 'Asim text."""

import json
import os
import sqlite3

import pytest

from src.arabic import normalize_arabic
from src.db import DEFAULT_DB_PATH
from src.quran_text import BOM, strip_basmalah_prefix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QURAN_TEXT = os.path.join(ROOT, "data", "quran_text_hafs.json")
BASMALAH = normalize_arabic("بسم الله الرحمن الرحيم")


@pytest.fixture(scope="module")
def ayahs():
    with open(QURAN_TEXT, encoding="utf-8") as f:
        return json.load(f)["ayahs"]


def test_strip_removes_prepended_basmalah_including_variants():
    assert strip_basmalah_prefix(2, 1, "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ الٓمٓ") == "الٓمٓ"
    # 95:1 and 97:1 spell the first word with a shaddah
    assert strip_basmalah_prefix(95, 1, "بِّسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ وَٱلتِّينِ وَٱلزَّيْتُونِ") == "وَٱلتِّينِ وَٱلزَّيْتُونِ"


def test_strip_keeps_genuine_basmalah_and_other_ayahs():
    fatihah = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"
    assert strip_basmalah_prefix(1, 1, BOM + fatihah) == fatihah
    naml_30 = "إِنَّهُۥ مِن سُلَيْمَٰنَ وَإِنَّهُۥ بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"
    assert strip_basmalah_prefix(27, 30, naml_30) == naml_30
    assert strip_basmalah_prefix(112, 1, "قُلْ هُوَ ٱللَّهُ أَحَدٌ") == "قُلْ هُوَ ٱللَّهُ أَحَدٌ"


def test_text_file_has_basmalah_only_in_fatihah_and_naml(ayahs):
    assert len(ayahs) == 6236
    with_basmalah = sorted(k for k, text in ayahs.items() if BASMALAH in normalize_arabic(text))
    assert with_basmalah == ["1:1", "27:30"]
    assert normalize_arabic(ayahs["2:1"]) == "الم"
    assert not any(BOM in text for text in ayahs.values())


@pytest.mark.parametrize("table", ["ayahs", "v_topic_ayahs"])
def test_database_ayah_1_has_no_prepended_basmalah(table):
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    try:
        rows = conn.execute(
            f"SELECT surah_number, text_rasmUthmani FROM {table} WHERE ayah_number = 1 AND surah_number != 1"
        ).fetchall()
    finally:
        conn.close()
    prefixed = sorted({s for s, text in rows if normalize_arabic(text).startswith(BASMALAH)})
    assert prefixed == []
