"""Arabic text normalization for search.

The Quran text is stored in RasmUthmani script (full diacritics, Quranic annotation
marks, rasm spellings such as ٱلصَّلَوٰةَ), while users type standard (imla'i)
spelling such as الصلاة. These helpers fold both into one comparable form.

Combining marks are invisible in source code, so every special character below
is spelled out with chr(<codepoint>).
"""

import re

ALEF = chr(0x0627)
YEH = chr(0x064A)
WAW = chr(0x0648)
HAMZAH = chr(0x0621)
TEH_MARBUTA = chr(0x0629)
HEH = chr(0x0647)
ALEF_MAKSURA = chr(0x0649)
SUPERSCRIPT_ALEF = chr(0x0670)


def _char_class(*ranges: tuple) -> str:
    return "[" + "".join(chr(a) if a == b else f"{chr(a)}-{chr(b)}" for a, b in ranges) + "]"


# Waw that carries no vowel and is followed by a superscript alef is a rasm
# placeholder for alef: ٱلصَّلَوٰةَ -> الصلاة, ٱلزَّكَوٰةَ -> الزكاة, ٱلْحَيَوٰةِ -> الحياة.
# A voweled waw (وَٰ as in ٱلسَّمَٰوَٰتِ) is a real waw and is left alone.
_RASM_WAW = re.compile(WAW + SUPERSCRIPT_ALEF)

# Harakah marks, Quranic annotation marks, tatweel and stray BOMs. The small yeh
# marks (U+06E6, U+06E7) are excluded here and resolved per reading below.
_MARKS = re.compile(_char_class(
    (0x0610, 0x061A),  # honorific signs
    (0x064B, 0x065F),  # harakah, shaddah, sukun, maddah, hamzah above/below
    (0x06D6, 0x06E5),  # Quranic annotation marks, small waw
    (0x06E8, 0x06ED),  # small noon, sajdah sign, stops, small low meem
    (0x0640, 0x0640),  # tatweel
    (0xFEFF, 0xFEFF),  # BOM
))
_SMALL_YEH = re.compile(_char_class((0x06E6, 0x06E7)))

_ALEF_VARIANTS = re.compile(_char_class((0x0622, 0x0623), (0x0625, 0x0625), (0x0671, 0x0671)))  # آ أ إ ٱ
_HAMZAH_ALEF = re.compile(HAMZAH + ALEF)  # ءا (RasmUthmani madd, e.g. ءَامَنُوا۟) -> ا, matching آمنوا
_SPACES = re.compile(r"\s+")


def _fold(text: str) -> str:
    text = _ALEF_VARIANTS.sub(ALEF, text)
    text = _HAMZAH_ALEF.sub(ALEF, text)
    text = text.replace(TEH_MARBUTA, HEH).replace(ALEF_MAKSURA, YEH)
    return _SPACES.sub(" ", text).strip().lower()


def normalize_arabic(text: str) -> str:
    """Normalizes a search query or a standard-spelling string (e.g. a topic title)."""
    if not text:
        return ""
    text = _RASM_WAW.sub(ALEF, text)
    text = _SMALL_YEH.sub("", _MARKS.sub("", text)).replace(SUPERSCRIPT_ALEF, "")
    return _fold(text)


def rasm_uthmani_search_text(text: str) -> str:
    """Builds the searchable form of a RasmUthmani ayah.

    The superscript alef is a real alef in standard spelling in some words
    (ٱلْعَٰلَمِينَ -> العالمين, ٱلْكِتَٰبُ -> الكتاب) and is dropped in others
    (ٱلرَّحْمَٰنِ -> الرحمن, هَٰذَا -> هذا). Likewise the small yeh is a real yeh in
    إِبْرَٰهِـۧمَ -> إبراهيم and يُحْىِۦ -> يحيي but not in بِهِۦ -> به. No single rule
    covers both, so the result holds both readings separated by a newline; a
    normalized query (which never contains a newline) matches if either
    reading contains it.
    """
    if not text:
        return ""
    base = _MARKS.sub("", _RASM_WAW.sub(ALEF, text))
    with_letters = _fold(_SMALL_YEH.sub(YEH, base).replace(SUPERSCRIPT_ALEF, ALEF))
    without_letters = _fold(_SMALL_YEH.sub("", base).replace(SUPERSCRIPT_ALEF, ""))
    if with_letters == without_letters:
        return with_letters
    return f"{with_letters}\n{without_letters}"
