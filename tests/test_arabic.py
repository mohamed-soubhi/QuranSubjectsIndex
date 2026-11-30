"""Tests for Arabic search normalization (Uthmani script vs. standard spelling)."""

import pytest
from src.arabic import normalize_arabic, uthmani_search_text


@pytest.mark.parametrize("uthmani, standard", [
    ("ٱلصَّلَوٰةَ", "الصلاة"),       # rasm waw -> alef
    ("ٱلزَّكَوٰةَ", "الزكاة"),
    ("ٱلْعَٰلَمِينَ", "العالمين"),     # superscript alef is a real alef
    ("ٱلْكِتَٰبُ", "الكتاب"),
    ("ٱلرَّحْمَٰنِ", "الرحمن"),       # superscript alef is dropped
    ("هَٰذَا", "هذا"),
    ("ٱلسَّمَٰوَٰتِ", "السماوات"),     # voweled waw stays a waw
    ("ءَامَنُوا۟", "آمنوا"),          # hamza + alef madd, small high zero
    ("مُوسَىٰ", "موسى"),
    ("إِبْرَٰهِـۧمَ", "إبراهيم"),      # tatweel and small yeh as a real yeh
    ("يُحْىِۦ", "يحيي"),
    ("بِهِۦ", "به"),                  # small yeh dropped
    ("ٱلْجَنَّةَ", "الجنة"),
    ("شَىْءٍ", "شيء"),
])
def test_uthmani_matches_standard_spelling(uthmani, standard):
    assert normalize_arabic(standard) in uthmani_search_text(uthmani).split("\n")


def test_normalize_query_strips_diacritics_and_folds_letters():
    assert normalize_arabic("الصَّلاة") == normalize_arabic("الصلاه") == "الصلاه"
    assert normalize_arabic("  أإآٱ  ") == "اااا"
    assert normalize_arabic("") == ""


def test_search_text_never_matches_across_readings():
    # Readings are newline-separated and normalized queries never contain a newline
    assert "\n" not in normalize_arabic("الرحمن\nالرحيم")
