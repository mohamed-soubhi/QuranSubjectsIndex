"""Cleanup of the downloaded Hafs 'an 'Asim Quran text.

The alquran.cloud "quran-uthmani" edition (terminology: ignore - external name)
prepends the basmalah to the text of the first ayah of every surah. In the Hafs 'an 'Asim count the basmalah is a
numbered ayah only in al-Fatihah (1:1); elsewhere it is recited before the
surah but is not part of ayah 1, and at-Tawbah (9) has none. So 2:1 must read
"الٓمٓ", not "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ الٓمٓ".
"""

from typing import Dict

from src.arabic import normalize_arabic

BOM = chr(0xFEFF)
BASMALAH_WORDS = 4
_BASMALAH_NORMALIZED = normalize_arabic("بسم الله الرحمن الرحيم")


def strip_basmalah_prefix(surah_number: int, ayah_number: int, text: str) -> str:
    """Returns the ayah text without a prepended basmalah or stray BOM.

    Only the first ayah of surahs other than al-Fatihah is touched. Words are
    compared by letters only, so diacritic variants (e.g. بِّسْمِ in 95:1 and
    97:1) are recognized too.
    """
    text = text.replace(BOM, "").strip()
    if ayah_number != 1 or surah_number == 1:
        return text

    words = text.split(" ")
    if normalize_arabic(" ".join(words[:BASMALAH_WORDS])) == _BASMALAH_NORMALIZED:
        text = " ".join(words[BASMALAH_WORDS:]).strip()
    return text


def clean_ayah_map(ayahs: Dict[str, str]) -> Dict[str, str]:
    """Applies strip_basmalah_prefix to a {"surah:ayah": text} map, keeping key order."""
    cleaned = {}
    for key, text in ayahs.items():
        surah, ayah = (int(part) for part in key.split(":"))
        cleaned[key] = strip_basmalah_prefix(surah, ayah, text)
    return cleaned
