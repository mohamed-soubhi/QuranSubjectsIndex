"""SQLite Database access and query utilities for QuranTopicsGDB."""

import os
import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from src.arabic import normalize_arabic

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quran_topics.db")


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Returns a SQLite connection with foreign keys and row factory enabled."""
    path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


TOPIC_COLUMNS = "t.id, t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section"
_SURAH_PREFIX = re.compile(r"^سوره\s*")  # "سورة" after normalization


def search_topics(query: str, db_path: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Performs ranked search across topic titles, parent hierarchies and cited Surahs.

    Matching ignores diacritics and spelling variants (الصلاه finds الصلاة), and
    ranks the same way as the website's explorer:

    Rank 1: Substring match in the topic title
    Rank 2: Match in the parent section or major topic
    Rank 3: Topics citing a Surah. Used when the query is a Surah number ("2"),
            names a Surah explicitly ("سورة البقرة", partial names allowed), or
            is exactly a Surah name ("البقرة").

    An explicit Surah query lists rank 3 first. Otherwise rank 3 is only
    returned when ranks 1 and 2 find nothing.
    """
    norm_query = normalize_arabic(query)
    if not norm_query:
        return []

    surah_query = _SURAH_PREFIX.sub("", norm_query).strip()
    is_number = surah_query.isdigit()
    is_explicit_surah = is_number or bool(_SURAH_PREFIX.match(norm_query))
    pattern = _like_pattern(norm_query)

    conn = get_connection(db_path)
    try:
        rank1 = [dict(row) for row in conn.execute(f"""
            SELECT {TOPIC_COLUMNS}, 1 AS rank FROM topics t
            WHERE t.title_search LIKE ? ESCAPE '\\'
            ORDER BY t.id
        """, (pattern,))]

        rank2 = [dict(row) for row in conn.execute(f"""
            SELECT {TOPIC_COLUMNS}, 2 AS rank FROM topics t
            WHERE (t.parent_section_search LIKE ? ESCAPE '\\' OR t.parent_major_search LIKE ? ESCAPE '\\')
              AND t.title_search NOT LIKE ? ESCAPE '\\'
            ORDER BY t.id
        """, (pattern, pattern, pattern))]

        surah_numbers = _matching_surahs(conn, surah_query, is_number, is_explicit_surah)
        rank3: List[Dict[str, Any]] = []
        if surah_numbers:
            seen = {r["id"] for r in rank1 + rank2}
            placeholders = ",".join("?" * len(surah_numbers))
            for row in conn.execute(f"""
                SELECT DISTINCT {TOPIC_COLUMNS}, 3 AS rank, s.surah_number AS matched_surah_number,
                       s.name_ar AS matched_surah_name_ar
                FROM topics t
                JOIN topic_references r ON r.topic_id = t.id
                JOIN surahs s ON s.surah_number = r.surah_number
                WHERE r.surah_number IN ({placeholders})
                ORDER BY t.id, s.surah_number
            """, surah_numbers):
                if row["id"] not in seen:
                    seen.add(row["id"])
                    rank3.append(dict(row))
    finally:
        conn.close()

    if is_explicit_surah:
        results = rank3 + rank1 + rank2
    else:
        results = rank1 + rank2 or rank3
    return results[:limit]


def _matching_surahs(conn: sqlite3.Connection, surah_query: str, is_number: bool, is_explicit: bool) -> List[int]:
    """Surah numbers a query refers to, following the explorer's rules."""
    if not surah_query:
        return []
    if is_number:
        number = int(surah_query)
        return [number] if 1 <= number <= 114 else []
    matches = []
    for number, name_ar in conn.execute("SELECT surah_number, name_ar FROM surahs ORDER BY surah_number"):
        name = normalize_arabic(name_ar)
        if name == surah_query or (is_explicit and surah_query in name):
            matches.append(number)
    return matches


def get_topic_by_id(topic_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Fetches a complete topic record including all references and Ayah texts."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute(f"SELECT {TOPIC_COLUMNS} FROM topics t WHERE t.id = ?", (topic_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None

    topic = dict(row)

    # Fetch references and ayahs
    cursor.execute("""
        SELECT r.id AS ref_id, r.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
               ra.from_ayah, ra.to_ayah, ra.is_range
        FROM topic_references r
        JOIN surahs s ON s.surah_number = r.surah_number
        JOIN reference_ayahs ra ON ra.reference_id = r.id
        WHERE r.topic_id = ?
        ORDER BY r.id, ra.from_ayah
    """, (topic_id,))

    references_map: Dict[int, Dict[str, Any]] = {}
    for r in cursor.fetchall():
        ref_id = r["ref_id"]
        if ref_id not in references_map:
            references_map[ref_id] = {
                "surah_number": r["surah_number"],
                "surah_name_ar": r["surah_name_ar"],
                "surah_name_en": r["surah_name_en"],
                "ayahs": []
            }
        
        # Fetch Ayah texts
        ayah_texts = []
        if r["is_range"]:
            cursor.execute("""
                SELECT ayah_number, text_rasmUthmani
                FROM ayahs
                WHERE surah_number = ? AND ayah_number BETWEEN ? AND ?
                ORDER BY ayah_number
            """, (r["surah_number"], r["from_ayah"], r["to_ayah"]))
        else:
            cursor.execute("""
                SELECT ayah_number, text_rasmUthmani
                FROM ayahs
                WHERE surah_number = ? AND ayah_number = ?
            """, (r["surah_number"], r["from_ayah"]))

        for a_row in cursor.fetchall():
            ayah_texts.append({
                "ayah_number": a_row["ayah_number"],
                "text_rasmUthmani": a_row["text_rasmUthmani"]
            })

        references_map[ref_id]["ayahs"].append({
            "from_ayah": r["from_ayah"],
            "to_ayah": r["to_ayah"],
            "is_range": bool(r["is_range"]),
            "texts": ayah_texts
        })

    topic["references"] = list(references_map.values())
    conn.close()
    return topic


def get_topics_by_ayah(surah_number: int, ayah_number: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Finds all topics citing a specific Ayah (either single or inside a range)."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT t.id, t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section,
                        ra.from_ayah, ra.to_ayah, ra.is_range
        FROM reference_ayahs ra
        JOIN topics t ON t.id = ra.topic_id
        WHERE ra.surah_number = ?
          AND ra.from_ayah <= ?
          AND ra.to_ayah >= ?
        ORDER BY t.page_number, t.id
    """, (surah_number, ayah_number, ayah_number))

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return results


def get_topic_ayah_texts(topic_id: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all individual Ayahs with authentic text associated with a given topic."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani,
               is_range, range_start, range_end
        FROM topic_ayahs
        WHERE topic_id = ?
        ORDER BY surah_number, ayah_number
    """, (topic_id,))

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def _like_pattern(text: str) -> str:
    """Wraps text in % wildcards, escaping LIKE metacharacters (use with ESCAPE '\\')."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_topic_ayahs(query: str, db_path: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Searches the cited Quranic Ayah texts and topic titles.

    Matching is diacritic-insensitive and accepts standard (imla'i) spelling,
    so "الصلاة" or "الصَّلاة" matches the RasmUthmani "ٱلصَّلَوٰةَ" (see src/arabic.py).
    """
    norm_query = normalize_arabic(query)
    if not norm_query:
        return []

    pattern = _like_pattern(norm_query)
    conn = get_connection(db_path)
    try:
        cursor = conn.execute("""
            SELECT ta.topic_id, ta.topic_title, ta.surah_number, ta.surah_name_ar, ta.ayah_number,
                   ta.text_rasmUthmani, ta.parent_major, ta.parent_section, ta.page_number
            FROM topic_ayahs ta
            JOIN ayahs a ON a.surah_number = ta.surah_number AND a.ayah_number = ta.ayah_number
            WHERE a.text_search LIKE ? ESCAPE '\\' OR ta.topic_title_search LIKE ? ESCAPE '\\'
            ORDER BY ta.id
            LIMIT ?
        """, (pattern, pattern, limit))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_database_stats(db_path: Optional[str] = None) -> Dict[str, int]:
    """Returns total counts for topics, references, citations, and ayahs."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    stats = {}
    for table in ["surahs", "topics", "topic_references", "reference_ayahs", "ayahs", "topic_ayahs"]:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        stats[table] = cursor.fetchone()[0]

    conn.close()
    return stats
