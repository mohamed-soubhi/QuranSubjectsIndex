"""Builds the Multi-Book SQLite Database (quran_topics.db) from curated JSON sources.

Includes:
- Books catalog (Book 1: Fahras Mawadi Al-Quran; Book 2: Mujam Mawadi Al-Quran)
- Surahs catalog (Arabic & English names, total ayahs)
- Topics across all books with hierarchical context (major topic, section, depth, path)
- References & Ayah ranges with relational foreign keys and erratum flags
- Complete canonical Quranic text (6,236 Ayahs, Hafs 'an 'Asim)
- Scholarly errata registry (confirmed printed-book misprints & duplicates)
- Extraction fixes log (visually verified OCR/parser corrections)
- Full-Text Search (FTS5, trigram) indexes over normalized Arabic search text
- Per-book and combined relational views for analytical queries
"""

import json
import os
import sqlite3
from typing import Any, Dict, List, Tuple

from src.arabic import normalize_arabic, rasm_uthmani_search_text
from src.quran_metadata import SURAHS
from export_topics_with_ayahs import generate_topics_with_ayahs
from export_ayah_statistics import generate_ayah_statistics
from mujam_mawadi_alquran.export_mujam_statistics import generate_mujam_statistics
from export_combined_statistics import generate_combined_statistics

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT_DIR, "data", "quran_topics.db")
TOPICS_JSON = os.path.join(ROOT_DIR, "data", "quran_topics.json")
MUJAM_JSON = os.path.join(ROOT_DIR, "mujam_mawadi_alquran", "mujam_curated.json")
QURAN_TEXT_JSON = os.path.join(ROOT_DIR, "data", "quran_text_hafs.json")

BOOK_1_ID = "book_1"
BOOK_2_ID = "book_2"

SURAH_NAMES_EN = {
    1: "Fatihah", 2: "Baqarah", 3: "Ali Imran", 4: "Nisa", 5: "Maidah",
    6: "Anam", 7: "Araf", 8: "Anfal", 9: "Tawbah", 10: "Yunus",
    11: "Hud", 12: "Yusuf", 13: "Rad", 14: "Ibrahim", 15: "Hijr",
    16: "Nahl", 17: "Isra", 18: "Kahf", 19: "Maryam", 20: "Taha",
    21: "Anbiya", 22: "Hajj", 23: "Muminun", 24: "Nur", 25: "Furqan",
    26: "Shuara", 27: "Naml", 28: "Qasas", 29: "Ankabut", 30: "Rum",
    31: "Luqman", 32: "Sajdah", 33: "Ahzab", 34: "Saba", 35: "Fatir",
    36: "Yasin", 37: "Saffat", 38: "Sad", 39: "Zumar", 40: "Ghafir",
    41: "Fussilat", 42: "Shura", 43: "Zukhruf", 44: "Dukhan", 45: "Jathiyah",
    46: "Ahqaf", 47: "Muhammad", 48: "Fath", 49: "Hujurat", 50: "Qaf",
    51: "Dhariyat", 52: "Tur", 53: "Najm", 54: "Qamar", 55: "Rahman",
    56: "Waqiah", 57: "Hadid", 58: "Mujadilah", 59: "Hashr", 60: "Mumtahanah",
    61: "Saff", 62: "Jumuah", 63: "Munafiqun", 64: "Taghabun", 65: "Talaq",
    66: "Tahrim", 67: "Mulk", 68: "Qalam", 69: "Haqqah", 70: "Maarij",
    71: "Nuh", 72: "Jinn", 73: "Muzzammil", 74: "Muddaththir", 75: "Qiyamah",
    76: "Insan", 77: "Mursalat", 78: "Naba", 79: "Naziat", 80: "Abasa",
    81: "Takwir", 82: "Infitar", 83: "Mutaffifin", 84: "Inshiqaq", 85: "Buruj",
    86: "Tariq", 87: "Ala", 88: "Ghashiyah", 89: "Fajr", 90: "Balad",
    91: "Shams", 92: "Layl", 93: "Duha", 94: "Sharh", 95: "Tin",
    96: "Alaq", 97: "Qadr", 98: "Bayyinah", 99: "Zalzalah", 100: "Adiyat",
    101: "Qariah", 102: "Takathur", 103: "Asr", 104: "Humazah", 105: "Fil",
    106: "Quraysh", 107: "Maun", 108: "Kawthar", 109: "Kafirun", 110: "Nasr",
    111: "Masad", 112: "Ikhlas", 113: "Falaq", 114: "Nas"
}

BOOK_1_LEVEL_DEPTH = {
    "major_topic": 0,
    "section": 1,
    "topic": 2,
    "subtopic": 3,
}


def _dedup_path(parts: List[str]) -> str:
    """Joins non-empty hierarchy segments without consecutive duplicates."""
    out: List[str] = []
    for part in parts:
        p = (part or "").strip()
        if p and (not out or out[-1] != p):
            out.append(p)
    return " › ".join(out)


def _ingest_book_1(
    cursor: sqlite3.Cursor,
    quran_text_dict: Dict[str, str],
    topics_json_path: str = TOPICS_JSON,
) -> None:
    """Ingests Book 1 (فهرس مواضيع القرآن الكريم) preserving Topic ID Contract (1..1292)."""
    with open(topics_json_path, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    cursor.execute("""
        INSERT INTO books (
            id, code, title_ar, title_en, author_ar, supervisor_ar, total_pages,
            riwayah, source_json, source_pdf, book_html, editorial_policy
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        BOOK_1_ID,
        "fahras_mawadi",
        "فهرس مواضيع القرآن الكريم",
        "Quran Subjects Index (Fahras Mawadi Al-Quran)",
        None,
        None,
        48,
        "hafs_an_asim",
        "data/quran_topics.json",
        "مواضيع القران.pdf",
        "book.html",
        "Preserve printed index text verbatim; document confirmed printed-book misprints (such as 77:78) without silently altering the printed source.",
    ))

    current_major = ""
    current_section = ""
    current_topic = ""

    for idx, topic_item in enumerate(topics_data.get("topics", []), 1):
        level = topic_item.get("level", "subtopic")
        title = topic_item.get("title", "").strip()
        page = topic_item.get("page_number")
        col = topic_item.get("column")
        source_topic_id = str(idx)

        if level == "major_topic":
            current_major = title
            current_section = ""
            current_topic = ""
        elif level == "section":
            current_section = title
            current_topic = ""
        elif level == "topic":
            current_topic = title

        depth = BOOK_1_LEVEL_DEPTH.get(level, 3)
        path_str = _dedup_path([
            current_major,
            current_section if depth >= 1 else "",
            current_topic if depth >= 2 else "",
            title,
        ])
        title_search = normalize_arabic(title)

        cursor.execute("""
            INSERT INTO topics (
                book_id, source_topic_id, title, level, page_number, column,
                parent_major, parent_section, depth, path,
                title_search, parent_major_search, parent_section_search
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            BOOK_1_ID, source_topic_id, title, level, page, col,
            current_major, current_section, depth, path_str,
            title_search, normalize_arabic(current_major), normalize_arabic(current_section),
        ))
        topic_id = cursor.lastrowid

        # Track deduplicated (surah_number, ayah_number) -> metadata for topic_ayahs
        ayah_entries: Dict[Tuple[int, int], Tuple[int, int, int, int, str, str, str]] = {}

        for ref in topic_item.get("references", []):
            s_num = int(ref.get("surah_number"))
            s_meta = SURAHS.get(s_num, {})
            name_ar = str(s_meta.get("name", f"سورة {s_num}"))
            name_en = SURAH_NAMES_EN.get(s_num, f"Surah {s_num}")
            max_ayahs = int(s_meta.get("total_ayahs", 0))

            cursor.execute("""
                INSERT INTO topic_references (book_id, topic_id, surah_number)
                VALUES (?, ?, ?)
            """, (BOOK_1_ID, topic_id, s_num))
            ref_id = cursor.lastrowid

            for ayah_spec in ref.get("ayahs", []):
                if isinstance(ayah_spec, list) and len(ayah_spec) == 2:
                    from_a, to_a = int(ayah_spec[0]), int(ayah_spec[1])
                    is_range = 1
                else:
                    from_a = to_a = int(ayah_spec)
                    is_range = 0

                is_oob = int(from_a < 1 or (max_ayahs > 0 and to_a > max_ayahs))

                cursor.execute("""
                    INSERT INTO reference_ayahs (
                        book_id, reference_id, topic_id, surah_number,
                        from_ayah, to_ayah, is_range, is_erratum
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (BOOK_1_ID, ref_id, topic_id, s_num, from_a, to_a, is_range, is_oob))

                if is_oob:
                    printed_str = f"{s_num}:{from_a}-{to_a}" if is_range else f"{s_num}:{from_a}"
                    cursor.execute("""
                        INSERT INTO errata (
                            book_id, topic_id, source_topic_id, page_number, column,
                            topic_title, erratum_type, printed, suggested_ref,
                            note_ar, note_en, reviewer_decision, reviewer_note
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        BOOK_1_ID, topic_id, source_topic_id, page, col,
                        title, "ayah_misprint", printed_str, None,
                        f"خطأ مطبعي مؤكد في الأصل: أُحيل إلى {printed_str} وسورة {name_ar} عدد آياتها {max_ayahs} آية فقط.",
                        f"Confirmed printed-book misprint: cites {printed_str}, but Surah {name_en} ({s_num}) has only {max_ayahs} Ayahs.",
                        "approved", "",
                    ))

                for a_num in range(from_a, to_a + 1):
                    if a_num < 1 or (max_ayahs > 0 and a_num > max_ayahs):
                        continue
                    key = f"{s_num}:{a_num}"
                    ayah_text = quran_text_dict.get(key)
                    if not ayah_text:
                        continue
                    pair = (s_num, a_num)
                    existing = ayah_entries.get(pair)
                    if existing is None or (existing[1] == 1 and is_range == 0):
                        ayah_entries[pair] = (
                            ref_id, is_range, from_a, to_a, ayah_text.strip(), name_ar, name_en
                        )

        for (s_num, a_num), (ref_id, is_range, from_a, to_a, ayah_text, name_ar, name_en) in ayah_entries.items():
            cursor.execute("""
                INSERT INTO topic_ayahs (
                    book_id, topic_id, source_topic_id, reference_id, surah_number, ayah_number,
                    text_rasmUthmani, topic_title, surah_name_ar, surah_name_en, level,
                    page_number, parent_major, parent_section, is_range, range_start,
                    range_end, topic_title_search
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                BOOK_1_ID, topic_id, source_topic_id, ref_id, s_num, a_num,
                ayah_text, title, name_ar, name_en, level,
                page, current_major, current_section, is_range, from_a,
                to_a, title_search,
            ))


def _ingest_book_2(
    cursor: sqlite3.Cursor,
    quran_text_dict: Dict[str, str],
    mujam_json_path: str = MUJAM_JSON,
) -> None:
    """Ingests Book 2 (معجم مواضيع القرآن الكريم) including its errata and extraction fixes."""
    with open(mujam_json_path, "r", encoding="utf-8") as f:
        mujam_data = json.load(f)

    meta = mujam_data.get("metadata", {})
    cursor.execute("""
        INSERT INTO books (
            id, code, title_ar, title_en, author_ar, supervisor_ar, total_pages,
            riwayah, source_json, source_pdf, book_html, editorial_policy
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        BOOK_2_ID,
        "mujam_mawadi",
        meta.get("title", "معجم مواضيع القرآن الكريم"),
        "Lexicon of Quranic Topics (Mujam Mawadi Al-Quran)",
        meta.get("author", "محمد فايز كامل"),
        meta.get("supervisor", "الدكتور علي أبو الخير"),
        32,
        meta.get("riwayah", "hafs_an_asim"),
        "mujam_mawadi_alquran/mujam_curated.json",
        "mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf",
        "mujam_mawadi_alquran/mujam_book.html",
        meta.get("editorial_policy", ""),
    ))

    source_to_db_id: Dict[str, int] = {}

    for item in mujam_data.get("topics", []):
        source_topic_id = str(item["id"])
        level = item.get("kind", "sub")
        title = (item.get("title") or "").strip()
        page = item.get("page")
        col = item.get("column")
        depth = int(item.get("depth", 0))
        path_list = [p.strip() for p in item.get("path", []) if p and p.strip()]
        parent_major = path_list[0] if path_list else ""
        parent_section = path_list[1] if len(path_list) >= 2 else ""
        path_str = " › ".join(path_list) if path_list else title
        title_search = normalize_arabic(title)

        cursor.execute("""
            INSERT INTO topics (
                book_id, source_topic_id, title, level, page_number, column,
                parent_major, parent_section, depth, path,
                title_search, parent_major_search, parent_section_search
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            BOOK_2_ID, source_topic_id, title, level, page, col,
            parent_major, parent_section, depth, path_str,
            title_search, normalize_arabic(parent_major), normalize_arabic(parent_section),
        ))
        topic_id = cursor.lastrowid
        source_to_db_id[source_topic_id] = topic_id

        # Group consecutive citations of the same valid Surah into topic_references
        ayah_entries: Dict[Tuple[int, int], Tuple[int, int, int, int, str, str, str]] = {}
        current_surah = None
        current_ref_id = None

        for ref in item.get("refs", []):
            s_num = int(ref["surah_number"])
            from_a = int(ref["ayah_from"])
            to_a = int(ref["ayah_to"])
            is_range = 1 if to_a > from_a else 0
            is_erratum = 1 if ref.get("is_erratum") else 0

            if s_num not in SURAHS:
                # Non-existent Surah erratum (e.g. 119:3 on t0201): preserved in errata table
                # without violating FOREIGN KEY (surah_number) REFERENCES surahs(surah_number).
                current_surah = None
                current_ref_id = None
                continue

            s_meta = SURAHS[s_num]
            name_ar = str(s_meta["name"])
            name_en = SURAH_NAMES_EN.get(s_num, f"Surah {s_num}")
            max_ayahs = int(s_meta["total_ayahs"])

            if s_num != current_surah:
                cursor.execute("""
                    INSERT INTO topic_references (book_id, topic_id, surah_number)
                    VALUES (?, ?, ?)
                """, (BOOK_2_ID, topic_id, s_num))
                current_ref_id = cursor.lastrowid
                current_surah = s_num

            cursor.execute("""
                INSERT INTO reference_ayahs (
                    book_id, reference_id, topic_id, surah_number,
                    from_ayah, to_ayah, is_range, is_erratum
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (BOOK_2_ID, current_ref_id, topic_id, s_num, from_a, to_a, is_range, is_erratum))

            for a_num in range(from_a, to_a + 1):
                if a_num < 1 or a_num > max_ayahs:
                    continue
                key = f"{s_num}:{a_num}"
                ayah_text = quran_text_dict.get(key)
                if not ayah_text:
                    continue
                pair = (s_num, a_num)
                existing = ayah_entries.get(pair)
                if existing is None or (existing[1] == 1 and is_range == 0):
                    ayah_entries[pair] = (
                        current_ref_id, is_range, from_a, to_a, ayah_text.strip(), name_ar, name_en
                    )

        for (s_num, a_num), (ref_id, is_range, from_a, to_a, ayah_text, name_ar, name_en) in ayah_entries.items():
            cursor.execute("""
                INSERT INTO topic_ayahs (
                    book_id, topic_id, source_topic_id, reference_id, surah_number, ayah_number,
                    text_rasmUthmani, topic_title, surah_name_ar, surah_name_en, level,
                    page_number, parent_major, parent_section, is_range, range_start,
                    range_end, topic_title_search
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                BOOK_2_ID, topic_id, source_topic_id, ref_id, s_num, a_num,
                ayah_text, title, name_ar, name_en, level,
                page, parent_major, parent_section, is_range, from_a,
                to_a, title_search,
            ))

    # Populate confirmed printed-book errata for Book 2
    for err in meta.get("confirmed_source_misprints", []):
        src_tid = str(err["topic_id"])
        cursor.execute("""
            INSERT INTO errata (
                book_id, topic_id, source_topic_id, page_number, column,
                topic_title, erratum_type, printed, suggested_ref,
                note_ar, note_en, reviewer_decision, reviewer_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            BOOK_2_ID,
            source_to_db_id.get(src_tid),
            src_tid,
            err.get("page"),
            err.get("column"),
            err.get("title", ""),
            err.get("erratum_type", "ayah_misprint"),
            err.get("printed", ""),
            err.get("suggested_ref"),
            err.get("note_ar", ""),
            err.get("note_en", ""),
            err.get("reviewer_decision"),
            err.get("reviewer_note", ""),
        ))

    # Populate visually verified OCR/parser extraction fixes for Book 2
    for fix in meta.get("extraction_fixes", []):
        src_tid = str(fix["topic_id"])
        cursor.execute("""
            INSERT INTO extraction_fixes (
                book_id, topic_id, source_topic_id, page_number, column,
                topic_title, before_value, after_value,
                reason_ar, reason_en, reviewer_decision, reviewer_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            BOOK_2_ID,
            source_to_db_id.get(src_tid),
            src_tid,
            fix.get("page"),
            fix.get("column"),
            fix.get("title", ""),
            fix.get("before", ""),
            fix.get("after", ""),
            fix.get("reason_ar", ""),
            fix.get("reason_en", ""),
            fix.get("reviewer_decision"),
            fix.get("reviewer_note", ""),
        ))


def build_database(db_path: str = DB_PATH) -> None:
    """Builds the complete multi-book SQLite database from curated JSON sources."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    # 1. Create Tables, Indexes, FTS5 Virtual Tables, and Views
    cursor.executescript("""
        CREATE TABLE books (
            id TEXT PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            title_ar TEXT NOT NULL,
            title_en TEXT NOT NULL,
            author_ar TEXT,
            supervisor_ar TEXT,
            total_pages INTEGER,
            riwayah TEXT NOT NULL DEFAULT 'hafs_an_asim',
            source_json TEXT NOT NULL,
            source_pdf TEXT,
            book_html TEXT,
            editorial_policy TEXT
        );

        CREATE TABLE surahs (
            surah_number INTEGER PRIMARY KEY,
            name_ar TEXT NOT NULL,
            name_en TEXT NOT NULL,
            total_ayahs INTEGER NOT NULL
        );

        CREATE TABLE topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL DEFAULT 'book_1' REFERENCES books(id) ON DELETE CASCADE,
            source_topic_id TEXT NOT NULL,
            title TEXT NOT NULL,
            level TEXT NOT NULL,
            page_number INTEGER,
            column TEXT,
            parent_major TEXT,
            parent_section TEXT,
            depth INTEGER NOT NULL DEFAULT 0,
            path TEXT NOT NULL DEFAULT '',
            -- Normalized forms for diacritic-insensitive search (see src/arabic.py)
            title_search TEXT NOT NULL,
            parent_major_search TEXT NOT NULL,
            parent_section_search TEXT NOT NULL,
            UNIQUE (book_id, source_topic_id)
        );

        CREATE TABLE topic_references (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL DEFAULT 'book_1' REFERENCES books(id) ON DELETE CASCADE,
            topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
            surah_number INTEGER NOT NULL REFERENCES surahs(surah_number)
        );

        CREATE TABLE reference_ayahs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL DEFAULT 'book_1' REFERENCES books(id) ON DELETE CASCADE,
            reference_id INTEGER NOT NULL REFERENCES topic_references(id) ON DELETE CASCADE,
            topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
            surah_number INTEGER NOT NULL REFERENCES surahs(surah_number),
            from_ayah INTEGER NOT NULL,
            to_ayah INTEGER NOT NULL,
            is_range INTEGER NOT NULL,
            is_erratum INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE ayahs (
            surah_number INTEGER NOT NULL REFERENCES surahs(surah_number),
            ayah_number INTEGER NOT NULL,
            text_rasmUthmani TEXT NOT NULL,
            -- Normalized form for diacritic-insensitive search (see src/arabic.py)
            text_search TEXT NOT NULL,
            PRIMARY KEY (surah_number, ayah_number)
        );

        CREATE TABLE topic_ayahs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL DEFAULT 'book_1' REFERENCES books(id) ON DELETE CASCADE,
            topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
            source_topic_id TEXT NOT NULL,
            reference_id INTEGER NOT NULL REFERENCES topic_references(id) ON DELETE CASCADE,
            surah_number INTEGER NOT NULL REFERENCES surahs(surah_number),
            ayah_number INTEGER NOT NULL,
            text_rasmUthmani TEXT NOT NULL,
            topic_title TEXT NOT NULL,
            surah_name_ar TEXT NOT NULL,
            surah_name_en TEXT NOT NULL,
            level TEXT NOT NULL,
            page_number INTEGER,
            parent_major TEXT,
            parent_section TEXT,
            is_range INTEGER NOT NULL DEFAULT 0,
            range_start INTEGER,
            range_end INTEGER,
            -- Normalized title for search; the ayah's search text lives on ayahs.text_search
            topic_title_search TEXT NOT NULL,
            UNIQUE (topic_id, surah_number, ayah_number),
            FOREIGN KEY (surah_number, ayah_number) REFERENCES ayahs(surah_number, ayah_number)
        );

        CREATE TABLE errata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
            source_topic_id TEXT NOT NULL,
            page_number INTEGER,
            column TEXT,
            topic_title TEXT NOT NULL,
            erratum_type TEXT NOT NULL,
            printed TEXT NOT NULL,
            suggested_ref TEXT,
            note_ar TEXT NOT NULL,
            note_en TEXT NOT NULL,
            reviewer_decision TEXT,
            reviewer_note TEXT
        );

        CREATE TABLE extraction_fixes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
            source_topic_id TEXT NOT NULL,
            page_number INTEGER,
            column TEXT,
            topic_title TEXT NOT NULL,
            before_value TEXT NOT NULL,
            after_value TEXT NOT NULL,
            reason_ar TEXT NOT NULL,
            reason_en TEXT NOT NULL,
            reviewer_decision TEXT,
            reviewer_note TEXT
        );

        -- Indexes for high-performance querying
        CREATE INDEX idx_topics_book ON topics(book_id);
        CREATE INDEX idx_topics_level ON topics(level);
        CREATE INDEX idx_topics_page ON topics(book_id, page_number);
        CREATE INDEX idx_ref_book ON topic_references(book_id);
        CREATE INDEX idx_ref_topic ON topic_references(topic_id);
        CREATE INDEX idx_ref_surah ON topic_references(surah_number);
        CREATE INDEX idx_ayahs_lookup ON reference_ayahs(surah_number, from_ayah, to_ayah);
        CREATE INDEX idx_ref_ayahs_book ON reference_ayahs(book_id);
        CREATE INDEX idx_ref_ayahs_topic ON reference_ayahs(topic_id);
        CREATE INDEX idx_topic_ayahs_book ON topic_ayahs(book_id);
        CREATE INDEX idx_topic_ayahs_topic ON topic_ayahs(topic_id);
        CREATE INDEX idx_topic_ayahs_surah_ayah ON topic_ayahs(surah_number, ayah_number);
        CREATE INDEX idx_topic_ayahs_book_surah_ayah ON topic_ayahs(book_id, surah_number, ayah_number);
        CREATE INDEX idx_topic_ayahs_page ON topic_ayahs(book_id, page_number);
        CREATE INDEX idx_errata_book ON errata(book_id);
        CREATE INDEX idx_errata_topic ON errata(topic_id);
        CREATE INDEX idx_fixes_book ON extraction_fixes(book_id);
        CREATE INDEX idx_fixes_topic ON extraction_fixes(topic_id);

        -- FTS5 indexes over the normalized search columns (see src/arabic.py).
        -- The trigram tokenizer matches any substring of 3+ characters, so
        --   SELECT rowid FROM ayahs_fts WHERE ayahs_fts MATCH '"الصلاه"'
        -- returns the same Ayahs as text_search LIKE '%الصلاه%', but from the index.
        -- Queries must be normalized the same way: src.arabic.normalize_arabic().
        -- Requires SQLite 3.34+.
        CREATE VIRTUAL TABLE ayahs_fts USING fts5(
            text_search,
            content='ayahs',
            tokenize='trigram'
        );

        CREATE VIRTUAL TABLE topics_fts USING fts5(
            title_search,
            parent_major_search,
            parent_section_search,
            content='topics',
            content_rowid='id',
            tokenize='trigram'
        );

        -- Views
        CREATE VIEW v_books_summary AS
        SELECT b.id AS book_id,
               b.code,
               b.title_ar,
               b.title_en,
               b.author_ar,
               b.supervisor_ar,
               b.total_pages,
               b.source_json,
               b.source_pdf,
               b.book_html,
               (SELECT COUNT(*) FROM topics t WHERE t.book_id = b.id) AS topic_count,
               (SELECT COUNT(DISTINCT ta.topic_id) FROM topic_ayahs ta WHERE ta.book_id = b.id) AS citing_topic_count,
               (SELECT COUNT(*) FROM topic_references r WHERE r.book_id = b.id) AS surah_reference_count,
               (SELECT COUNT(*) FROM reference_ayahs ra WHERE ra.book_id = b.id) AS ayah_entry_count,
               (SELECT COUNT(*) FROM topic_ayahs ta WHERE ta.book_id = b.id) AS topic_ayah_mapping_count,
               (SELECT COUNT(*) FROM (
                   SELECT DISTINCT ta.surah_number, ta.ayah_number
                   FROM topic_ayahs ta WHERE ta.book_id = b.id
               )) AS unique_ayahs_covered,
               ROUND(100.0 * (SELECT COUNT(*) FROM (
                   SELECT DISTINCT ta.surah_number, ta.ayah_number
                   FROM topic_ayahs ta WHERE ta.book_id = b.id
               )) / (SELECT COUNT(*) FROM ayahs), 2) AS coverage_pct,
               (SELECT COUNT(*) FROM errata e WHERE e.book_id = b.id) AS errata_count,
               (SELECT COUNT(*) FROM extraction_fixes f WHERE f.book_id = b.id) AS extraction_fix_count
        FROM books b
        ORDER BY b.id;

        CREATE VIEW v_topics_summary AS
        SELECT t.id, t.book_id, t.source_topic_id, b.title_ar AS book_title_ar,
               t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section,
               t.depth, t.path,
               COUNT(DISTINCT r.id) AS total_surah_citations,
               COUNT(ra.id) AS total_ayah_entries
        FROM topics t
        JOIN books b ON b.id = t.book_id
        LEFT JOIN topic_references r ON r.topic_id = t.id
        LEFT JOIN reference_ayahs ra ON ra.topic_id = t.id
        GROUP BY t.id;

        CREATE VIEW v_topic_citations AS
        SELECT t.id AS topic_id, t.book_id, t.source_topic_id,
               t.title AS topic_title, t.level, t.page_number,
               s.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
               ra.from_ayah, ra.to_ayah, ra.is_range, ra.is_erratum
        FROM topics t
        JOIN topic_references r ON r.topic_id = t.id
        JOIN surahs s ON s.surah_number = r.surah_number
        JOIN reference_ayahs ra ON ra.reference_id = r.id
        ORDER BY t.id, s.surah_number, ra.from_ayah;

        CREATE VIEW v_topic_ayahs AS
        SELECT ta.id, ta.book_id, ta.topic_id, ta.source_topic_id, ta.reference_id,
               ta.surah_number, ta.surah_name_ar, ta.surah_name_en,
               ta.ayah_number, ta.text_rasmUthmani, ta.topic_title, ta.level, ta.page_number,
               ta.parent_major, ta.parent_section, ta.is_range, ta.range_start, ta.range_end
        FROM topic_ayahs ta;

        -- Per-book Ayah topic statistics (all books x 6,236 canonical Ayahs)
        CREATE VIEW v_ayah_topic_stats_by_book AS
        WITH tagged AS (
            SELECT book_id, topic_id, surah_number, ayah_number,
                   MAX(parent_major) AS parent_major,
                   MIN(is_range) AS is_range
            FROM topic_ayahs
            GROUP BY book_id, topic_id, surah_number, ayah_number
        )
        SELECT b.id AS book_id,
               a.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
               a.ayah_number, a.text_rasmUthmani,
               COUNT(t.topic_id) AS tag_count,
               COUNT(DISTINCT NULLIF(t.parent_major, '')) AS major_topic_count,
               COALESCE(SUM(CASE WHEN t.is_range = 0 THEN 1 ELSE 0 END), 0) AS single_tag_count,
               COALESCE(SUM(CASE WHEN t.is_range = 1 THEN 1 ELSE 0 END), 0) AS range_tag_count
        FROM books b
        CROSS JOIN ayahs a
        JOIN surahs s ON s.surah_number = a.surah_number
        LEFT JOIN tagged t
               ON t.book_id = b.id
              AND t.surah_number = a.surah_number
              AND t.ayah_number = a.ayah_number
        GROUP BY b.id, a.surah_number, a.ayah_number;

        -- Book 1 Ayah topic statistics (matches data/quran_ayah_statistics.json)
        CREATE VIEW v_ayah_topic_stats AS
        SELECT surah_number, surah_name_ar, surah_name_en,
               ayah_number, text_rasmUthmani,
               tag_count, major_topic_count, single_tag_count, range_tag_count
        FROM v_ayah_topic_stats_by_book
        WHERE book_id = 'book_1';

        -- Combined multi-book Ayah topic statistics across all books
        CREATE VIEW v_ayah_topic_stats_combined AS
        WITH tagged AS (
            SELECT book_id, topic_id, surah_number, ayah_number,
                   MAX(parent_major) AS parent_major,
                   MIN(is_range) AS is_range
            FROM topic_ayahs
            GROUP BY book_id, topic_id, surah_number, ayah_number
        )
        SELECT a.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
               a.ayah_number, a.text_rasmUthmani,
               COUNT(DISTINCT t.book_id) AS book_count,
               COUNT(t.topic_id) AS tag_count,
               COUNT(DISTINCT CASE
                   WHEN NULLIF(t.parent_major, '') IS NOT NULL
                   THEN t.book_id || ':' || t.parent_major
               END) AS major_topic_count,
               COALESCE(SUM(CASE WHEN t.is_range = 0 THEN 1 ELSE 0 END), 0) AS single_tag_count,
               COALESCE(SUM(CASE WHEN t.is_range = 1 THEN 1 ELSE 0 END), 0) AS range_tag_count
        FROM ayahs a
        JOIN surahs s ON s.surah_number = a.surah_number
        LEFT JOIN tagged t
               ON t.surah_number = a.surah_number
              AND t.ayah_number = a.ayah_number
        GROUP BY a.surah_number, a.ayah_number;
    """)

    # 2. Populate Surahs
    print("Populating Surahs table...")
    surah_rows = []
    for num, meta in sorted(SURAHS.items()):
        name_ar = str(meta["name"])
        name_en = SURAH_NAMES_EN.get(num, f"Surah {num}")
        total = int(meta["total_ayahs"])
        surah_rows.append((num, name_ar, name_en, total))
    cursor.executemany("INSERT INTO surahs VALUES (?, ?, ?, ?)", surah_rows)

    # 3. Populate Ayahs
    print("Populating Ayahs table from Hafs Quranic text...")
    with open(QURAN_TEXT_JSON, "r", encoding="utf-8") as f:
        quran_text_data = json.load(f)

    quran_text_dict = quran_text_data.get("ayahs", {})
    ayah_rows = []
    for key, text in quran_text_dict.items():
        s_str, a_str = key.split(":")
        ayah_rows.append((int(s_str), int(a_str), text.strip(), rasm_uthmani_search_text(text)))
    cursor.executemany("INSERT INTO ayahs VALUES (?, ?, ?, ?)", ayah_rows)

    # 4. Ingest Book 1 and Book 2
    print("Ingesting Book 1 (فهرس مواضيع القرآن الكريم)...")
    _ingest_book_1(cursor, quran_text_dict, TOPICS_JSON)

    print("Ingesting Book 2 (معجم مواضيع القرآن الكريم)...")
    _ingest_book_2(cursor, quran_text_dict, MUJAM_JSON)

    # 5. Build FTS5 indexes from their content tables
    print("Building FTS5 full-text indexes...")
    for fts_table in ("ayahs_fts", "topics_fts"):
        cursor.execute(f"INSERT INTO {fts_table}({fts_table}) VALUES ('rebuild')")
        cursor.execute(f"INSERT INTO {fts_table}({fts_table}) VALUES ('optimize')")

    conn.commit()

    # 6. Integrity and Foreign Key Checks
    print("Verifying database integrity...")
    cursor.execute("PRAGMA integrity_check;")
    integrity = cursor.fetchall()
    if integrity != [("ok",)]:
        conn.close()
        raise RuntimeError(f"Integrity check failed: {integrity}")

    cursor.execute("PRAGMA foreign_key_check;")
    fk_errors = cursor.fetchall()
    if fk_errors:
        conn.close()
        raise RuntimeError(f"Foreign key violations found: {fk_errors}")

    # Summary
    totals = {}
    for tbl in ("books", "surahs", "ayahs", "topics", "topic_references", "reference_ayahs", "topic_ayahs", "errata", "extraction_fixes"):
        totals[tbl] = cursor.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]

    book_rows = cursor.execute(
        "SELECT book_id, title_ar, topic_count, citing_topic_count, ayah_entry_count, "
        "topic_ayah_mapping_count, unique_ayahs_covered, coverage_pct, errata_count, extraction_fix_count "
        "FROM v_books_summary"
    ).fetchall()
    combined_tagged = cursor.execute(
        "SELECT COUNT(*) FROM v_ayah_topic_stats_combined WHERE tag_count > 0"
    ).fetchone()[0]

    db_size_mb = os.path.getsize(db_path) / (1024 * 1024)
    conn.close()

    print(f"\nSuccessfully built multi-book {db_path} ({db_size_mb:.2f} MB):")
    print(f"  Books:            {totals['books']}")
    print(f"  Surahs:           {totals['surahs']}")
    print(f"  Ayahs:            {totals['ayahs']}")
    print(f"  Topics:           {totals['topics']}")
    print(f"  Surah References: {totals['topic_references']}")
    print(f"  Ayah Entries:     {totals['reference_ayahs']}")
    print(f"  Topic Ayahs:      {totals['topic_ayahs']}")
    print(f"  Errata:           {totals['errata']}")
    print(f"  Extraction Fixes: {totals['extraction_fixes']}")
    print(f"  Combined Unique Ayahs Covered: {combined_tagged} / {totals['ayahs']} ({100.0 * combined_tagged / totals['ayahs']:.2f}%)")
    for row in book_rows:
        print(
            f"    - {row[0]} ({row[1]}): {row[2]} topics ({row[3]} citing), "
            f"{row[4]} citations, {row[5]} mappings, {row[6]}/6236 ({row[7]}%), "
            f"{row[8]} errata, {row[9]} fixes"
        )

    # Synchronize and export the rich JSON with embedded Ayahs (Book 1 contract)
    print("\nEnsuring data/quran_topics_with_ayahs.json is up to date...")
    generate_topics_with_ayahs()

    # Synchronize and export Ayah-level topic statistics JSON (Book 1 contract)
    print("\nEnsuring data/quran_ayah_statistics.json is up to date...")
    generate_ayah_statistics()

    # Synchronize and export Book 2 Ayah-level topic statistics JSON
    print("\nEnsuring mujam_mawadi_alquran/mujam_ayah_statistics.json is up to date...")
    generate_mujam_statistics()

    # Synchronize and export Combined Multi-Book Ayah statistics JSON
    print("\nEnsuring data/combined_ayah_statistics.json is up to date...")
    generate_combined_statistics()


if __name__ == "__main__":
    build_database()
