"""SQLite Database access and query utilities for QuranSubjectsIndex (Multi-Book)."""

import os
import re
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from src.arabic import normalize_arabic

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quran_topics.db")
BOOK_1_ID = "book_1"
BOOK_2_ID = "book_2"


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Returns a SQLite connection with foreign keys and row factory enabled."""
    path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def _connect(db_path: Optional[str] = None) -> Iterator[sqlite3.Connection]:
    """Yields a connection that is closed even if a query raises.

    (sqlite3.Connection's own `with` block only commits or rolls back; it does
    not close the connection.)
    """
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


TOPIC_COLUMNS = (
    "t.id, t.book_id, t.source_topic_id, b.title_ar AS book_title_ar, "
    "t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section, "
    "t.depth, t.path"
)
_SURAH_PREFIX = re.compile(r"^سوره\s*")  # "سورة" after normalization


def _like_pattern(text: str) -> str:
    """Wraps text in % wildcards, escaping LIKE metacharacters (use with ESCAPE '\\')."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _is_combined_scope(book_id: Optional[str]) -> bool:
    return book_id is None or book_id == "all"


def get_books(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all indexed books with summary counts and coverage metrics."""
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM v_books_summary ORDER BY book_id").fetchall()
    return [dict(row) for row in rows]


def get_errata(book_id: Optional[str] = None, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns confirmed printed-book errata records, optionally filtered by book_id."""
    with _connect(db_path) as conn:
        if book_id is not None and book_id != "all":
            rows = conn.execute("""
                SELECT e.id, e.book_id, b.title_ar AS book_title_ar, e.topic_id, e.source_topic_id,
                       e.page_number, e.column, e.topic_title, e.erratum_type, e.printed,
                       e.suggested_ref, e.note_ar, e.note_en, e.reviewer_decision, e.reviewer_note
                FROM errata e
                JOIN books b ON b.id = e.book_id
                WHERE e.book_id = ?
                ORDER BY e.book_id, e.page_number, e.id
            """, (book_id,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT e.id, e.book_id, b.title_ar AS book_title_ar, e.topic_id, e.source_topic_id,
                       e.page_number, e.column, e.topic_title, e.erratum_type, e.printed,
                       e.suggested_ref, e.note_ar, e.note_en, e.reviewer_decision, e.reviewer_note
                FROM errata e
                JOIN books b ON b.id = e.book_id
                ORDER BY e.book_id, e.page_number, e.id
            """).fetchall()
    return [dict(row) for row in rows]


def get_extraction_fixes(book_id: Optional[str] = None, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns visually verified OCR/parser extraction fixes, optionally filtered by book_id."""
    with _connect(db_path) as conn:
        if book_id is not None and book_id != "all":
            rows = conn.execute("""
                SELECT f.id, f.book_id, b.title_ar AS book_title_ar, f.topic_id, f.source_topic_id,
                       f.page_number, f.column, f.topic_title, f.before_value, f.after_value,
                       f.reason_ar, f.reason_en, f.reviewer_decision, f.reviewer_note
                FROM extraction_fixes f
                JOIN books b ON b.id = f.book_id
                WHERE f.book_id = ?
                ORDER BY f.book_id, f.page_number, f.id
            """, (book_id,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT f.id, f.book_id, b.title_ar AS book_title_ar, f.topic_id, f.source_topic_id,
                       f.page_number, f.column, f.topic_title, f.before_value, f.after_value,
                       f.reason_ar, f.reason_en, f.reviewer_decision, f.reviewer_note
                FROM extraction_fixes f
                JOIN books b ON b.id = f.book_id
                ORDER BY f.book_id, f.page_number, f.id
            """).fetchall()
    return [dict(row) for row in rows]


def search_topics(
    query: str,
    db_path: Optional[str] = None,
    limit: int = 50,
    book_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Performs ranked search across topic titles, parent hierarchies and cited Surahs.

    Pass book_id='book_1' or 'book_2' to restrict results to a single book; omit
    (or pass None/'all') to search across all indexed books.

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

    book_filter_sql = ""
    book_params: tuple = ()
    if not _is_combined_scope(book_id):
        book_filter_sql = " AND t.book_id = ?"
        book_params = (book_id,)

    with _connect(db_path) as conn:
        rank1 = [dict(row) for row in conn.execute(f"""
            SELECT {TOPIC_COLUMNS}, 1 AS rank
            FROM topics t
            JOIN books b ON b.id = t.book_id
            WHERE t.title_search LIKE ? ESCAPE '\\'{book_filter_sql}
            ORDER BY t.id
        """, (pattern,) + book_params)]

        rank2 = [dict(row) for row in conn.execute(f"""
            SELECT {TOPIC_COLUMNS}, 2 AS rank
            FROM topics t
            JOIN books b ON b.id = t.book_id
            WHERE (t.parent_section_search LIKE ? ESCAPE '\\' OR t.parent_major_search LIKE ? ESCAPE '\\')
              AND t.title_search NOT LIKE ? ESCAPE '\\'{book_filter_sql}
            ORDER BY t.id
        """, (pattern, pattern, pattern) + book_params)]

        surah_numbers = _matching_surahs(conn, surah_query, is_number, is_explicit_surah)
        rank3: List[Dict[str, Any]] = []
        if surah_numbers:
            seen = {r["id"] for r in rank1 + rank2}
            placeholders = ",".join("?" * len(surah_numbers))
            for row in conn.execute(f"""
                SELECT DISTINCT {TOPIC_COLUMNS}, 3 AS rank, s.surah_number AS matched_surah_number,
                       s.name_ar AS matched_surah_name_ar
                FROM topics t
                JOIN books b ON b.id = t.book_id
                JOIN topic_references r ON r.topic_id = t.id
                JOIN surahs s ON s.surah_number = r.surah_number
                WHERE r.surah_number IN ({placeholders}){book_filter_sql}
                ORDER BY t.id, s.surah_number
            """, tuple(surah_numbers) + book_params):
                if row["id"] not in seen:
                    seen.add(row["id"])
                    rank3.append(dict(row))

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
    """Fetches a complete topic record including all references and Ayah texts.

    References, citation entries and Ayah texts come from a single joined query.
    A citation outside the Surah (a documented erratum such as 77:78) keeps its
    entry with an empty "texts" list.
    """
    with _connect(db_path) as conn:
        row = conn.execute(f"""
            SELECT {TOPIC_COLUMNS}
            FROM topics t
            JOIN books b ON b.id = t.book_id
            WHERE t.id = ?
        """, (topic_id,)).fetchone()
        if not row:
            return None
        rows = conn.execute("""
            SELECT r.id AS ref_id, r.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
                   ra.id AS entry_id, ra.from_ayah, ra.to_ayah, ra.is_range,
                   a.ayah_number, a.text_rasmUthmani
            FROM topic_references r
            JOIN surahs s ON s.surah_number = r.surah_number
            JOIN reference_ayahs ra ON ra.reference_id = r.id
            LEFT JOIN ayahs a ON a.surah_number = r.surah_number
                             AND a.ayah_number BETWEEN ra.from_ayah AND ra.to_ayah
            WHERE r.topic_id = ?
            ORDER BY r.id, ra.from_ayah, ra.id, a.ayah_number
        """, (topic_id,)).fetchall()

    topic = dict(row)
    references: Dict[int, Dict[str, Any]] = {}
    entries: Dict[int, Dict[str, Any]] = {}
    for r in rows:
        reference = references.get(r["ref_id"])
        if reference is None:
            reference = references[r["ref_id"]] = {
                "surah_number": r["surah_number"],
                "surah_name_ar": r["surah_name_ar"],
                "surah_name_en": r["surah_name_en"],
                "ayahs": [],
            }
        entry = entries.get(r["entry_id"])
        if entry is None:
            entry = entries[r["entry_id"]] = {
                "from_ayah": r["from_ayah"],
                "to_ayah": r["to_ayah"],
                "is_range": bool(r["is_range"]),
                "texts": [],
            }
            reference["ayahs"].append(entry)
        if r["ayah_number"] is not None:
            entry["texts"].append({"ayah_number": r["ayah_number"], "text_rasmUthmani": r["text_rasmUthmani"]})

    topic["references"] = list(references.values())
    return topic


def get_topics_by_ayah(
    surah_number: int,
    ayah_number: int,
    db_path: Optional[str] = None,
    book_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Finds all topics citing a specific Ayah (either single or inside a range)."""
    book_filter = ""
    params: tuple = (surah_number, ayah_number, ayah_number)
    if not _is_combined_scope(book_id):
        book_filter = " AND t.book_id = ?"
        params = params + (book_id,)

    with _connect(db_path) as conn:
        rows = conn.execute(f"""
            SELECT DISTINCT t.id, t.book_id, t.source_topic_id, b.title_ar AS book_title_ar,
                            t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section,
                            ra.from_ayah, ra.to_ayah, ra.is_range
            FROM reference_ayahs ra
            JOIN topics t ON t.id = ra.topic_id
            JOIN books b ON b.id = t.book_id
            WHERE ra.surah_number = ?
              AND ra.from_ayah <= ?
              AND ra.to_ayah >= ?{book_filter}
            ORDER BY t.book_id, t.page_number, t.id
        """, params).fetchall()
    return [dict(row) for row in rows]


def get_topic_ayah_texts(topic_id: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all individual Ayahs with authentic text associated with a given topic."""
    with _connect(db_path) as conn:
        rows = conn.execute("""
            SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani,
                   is_range, range_start, range_end
            FROM v_topic_ayahs
            WHERE topic_id = ?
            ORDER BY surah_number, ayah_number
        """, (topic_id,)).fetchall()
    return [dict(row) for row in rows]


def search_topic_ayahs(
    query: str,
    db_path: Optional[str] = None,
    limit: int = 50,
    book_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Searches the cited Quranic Ayah texts and topic titles.

    Matching is diacritic-insensitive and accepts standard (imla'i) spelling,
    so "الصلاة" or "الصَّلاة" matches the RasmUthmani "ٱلصَّلَوٰةَ" (see src/arabic.py).
    """
    norm_query = normalize_arabic(query)
    if not norm_query:
        return []

    if _use_trigram_index(norm_query):
        phrase = _fts_phrase(norm_query)
        matching_ids = """
            SELECT ta.id FROM ayahs_fts f
            JOIN ayahs a ON a.rowid = f.rowid
            JOIN topic_ayahs ta ON ta.surah_number = a.surah_number AND ta.ayah_number = a.ayah_number
            WHERE ayahs_fts MATCH ?
            UNION
            SELECT ta.id FROM topics_fts f
            JOIN topic_ayahs ta ON ta.topic_id = f.rowid
            WHERE topics_fts MATCH ?
        """
        params: tuple = (phrase, f"title_search : {phrase}")
    else:
        pattern = _like_pattern(norm_query)
        matching_ids = """
            SELECT ta.id FROM topic_ayahs ta
            JOIN ayahs a ON a.surah_number = ta.surah_number AND a.ayah_number = ta.ayah_number
            JOIN topics t ON t.id = ta.topic_id
            WHERE a.text_search LIKE ? ESCAPE '\\' OR t.title_search LIKE ? ESCAPE '\\'
        """
        params = (pattern, pattern)

    book_filter = ""
    if not _is_combined_scope(book_id):
        book_filter = " AND ta.book_id = ?"
        params = params + (book_id,)

    with _connect(db_path) as conn:
        rows = conn.execute(f"""
            SELECT ta.book_id, ta.topic_id, ta.source_topic_id, ta.topic_title,
                   ta.surah_number, ta.surah_name_ar, ta.ayah_number,
                   ta.text_rasmUthmani, ta.parent_major, ta.parent_section, ta.page_number
            FROM v_topic_ayahs ta
            WHERE ta.id IN ({matching_ids}){book_filter}
            ORDER BY ta.id
            LIMIT ?
        """, params + (limit,)).fetchall()
    return [dict(row) for row in rows]


# FTS5's trigram tokenizer (SQLite 3.34+) matches substrings of 3+ characters.
_TRIGRAM_AVAILABLE = sqlite3.sqlite_version_info >= (3, 34, 0)


def _use_trigram_index(norm_query: str) -> bool:
    return _TRIGRAM_AVAILABLE and len(norm_query) >= 3


def _fts_phrase(text: str) -> str:
    """Quotes text as a single FTS5 phrase, so operators inside it are literal."""
    return '"' + text.replace('"', '""') + '"'


def get_database_stats(db_path: Optional[str] = None, book_id: Optional[str] = None) -> Dict[str, int]:
    """Returns row counts across the whole database, or scoped to a single book_id."""
    with _connect(db_path) as conn:
        if _is_combined_scope(book_id):
            return {
                table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in (
                    "books", "surahs", "topics", "topic_references", "reference_ayahs",
                    "ayahs", "topic_ayahs", "errata", "extraction_fixes",
                )
            }
        counts = {
            "surahs": conn.execute("SELECT COUNT(*) FROM surahs").fetchone()[0],
            "ayahs": conn.execute("SELECT COUNT(*) FROM ayahs").fetchone()[0],
        }
        for table in ("topics", "topic_references", "reference_ayahs", "topic_ayahs", "errata", "extraction_fixes"):
            counts[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE book_id = ?", (book_id,)
            ).fetchone()[0]
        return counts


def get_top_tagged_ayahs(
    limit: int = 50,
    surah_number: Optional[int] = None,
    db_path: Optional[str] = None,
    book_id: Optional[str] = BOOK_1_ID,
) -> List[Dict[str, Any]]:
    """Returns Ayahs ranked by number of distinct citing topics.

    Defaults to book_id='book_1' (matching data/quran_ayah_statistics.json).
    Pass book_id='book_2' for Book 2, or book_id='all'/None for combined multi-book stats.
    """
    with _connect(db_path) as conn:
        if _is_combined_scope(book_id):
            if surah_number is not None:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                           text_rasmUthmani, book_count, tag_count, major_topic_count,
                           single_tag_count, range_tag_count
                    FROM v_ayah_topic_stats_combined
                    WHERE surah_number = ? AND tag_count > 0
                    ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                    LIMIT ?
                """, (surah_number, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                           text_rasmUthmani, book_count, tag_count, major_topic_count,
                           single_tag_count, range_tag_count
                    FROM v_ayah_topic_stats_combined
                    WHERE tag_count > 0
                    ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                    LIMIT ?
                """, (limit,)).fetchall()
        else:
            if surah_number is not None:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                           text_rasmUthmani, tag_count, major_topic_count,
                           single_tag_count, range_tag_count
                    FROM v_ayah_topic_stats_by_book
                    WHERE book_id = ? AND surah_number = ? AND tag_count > 0
                    ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                    LIMIT ?
                """, (book_id, surah_number, limit)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                           text_rasmUthmani, tag_count, major_topic_count,
                           single_tag_count, range_tag_count
                    FROM v_ayah_topic_stats_by_book
                    WHERE book_id = ? AND tag_count > 0
                    ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                    LIMIT ?
                """, (book_id, limit)).fetchall()
    return [dict(row) for row in rows]


def get_ayah_tag_summary(
    db_path: Optional[str] = None,
    book_id: Optional[str] = BOOK_1_ID,
) -> Dict[str, Any]:
    """Returns global Ayah tagging statistics.

    Defaults to book_id='book_1' (exact match with data/quran_ayah_statistics.json).
    Pass book_id='book_2' for Book 2, or book_id='all'/None for combined multi-book coverage.
    """
    with _connect(db_path) as conn:
        if _is_combined_scope(book_id):
            row = conn.execute("""
                SELECT COUNT(*) AS total_ayahs,
                       SUM(CASE WHEN tag_count > 0 THEN 1 ELSE 0 END) AS tagged_ayahs,
                       SUM(CASE WHEN tag_count = 0 THEN 1 ELSE 0 END) AS untagged_ayahs,
                       COALESCE(SUM(tag_count), 0) AS total_tag_mappings,
                       COALESCE(SUM(single_tag_count), 0) AS single_citation_mappings,
                       COALESCE(SUM(range_tag_count), 0) AS range_citation_mappings,
                       COALESCE(MAX(tag_count), 0) AS max_tags_on_single_ayah,
                       COALESCE(MAX(major_topic_count), 0) AS max_major_topics_on_single_ayah
                FROM v_ayah_topic_stats_combined
            """).fetchone()
            citing_topics = conn.execute(
                "SELECT COUNT(DISTINCT topic_id) FROM topic_ayahs"
            ).fetchone()[0]
            tagged_counts = [
                r[0] for r in conn.execute(
                    "SELECT tag_count FROM v_ayah_topic_stats_combined WHERE tag_count > 0 ORDER BY tag_count"
                ).fetchall()
            ]
        else:
            row = conn.execute("""
                SELECT COUNT(*) AS total_ayahs,
                       SUM(CASE WHEN tag_count > 0 THEN 1 ELSE 0 END) AS tagged_ayahs,
                       SUM(CASE WHEN tag_count = 0 THEN 1 ELSE 0 END) AS untagged_ayahs,
                       COALESCE(SUM(tag_count), 0) AS total_tag_mappings,
                       COALESCE(SUM(single_tag_count), 0) AS single_citation_mappings,
                       COALESCE(SUM(range_tag_count), 0) AS range_citation_mappings,
                       COALESCE(MAX(tag_count), 0) AS max_tags_on_single_ayah,
                       COALESCE(MAX(major_topic_count), 0) AS max_major_topics_on_single_ayah
                FROM v_ayah_topic_stats_by_book
                WHERE book_id = ?
            """, (book_id,)).fetchone()
            citing_topics = conn.execute(
                "SELECT COUNT(DISTINCT topic_id) FROM topic_ayahs WHERE book_id = ?", (book_id,)
            ).fetchone()[0]
            tagged_counts = [
                r[0] for r in conn.execute(
                    "SELECT tag_count FROM v_ayah_topic_stats_by_book WHERE book_id = ? AND tag_count > 0 ORDER BY tag_count",
                    (book_id,),
                ).fetchall()
            ]

    total = int(row["total_ayahs"] or 0)
    tagged = int(row["tagged_ayahs"] or 0)
    untagged = int(row["untagged_ayahs"] or 0)
    total_mappings = int(row["total_tag_mappings"] or 0)

    if tagged_counts:
        mid = len(tagged_counts) // 2
        if len(tagged_counts) % 2 == 1:
            median_val: Any = tagged_counts[mid]
        else:
            avg_mid = (tagged_counts[mid - 1] + tagged_counts[mid]) / 2.0
            median_val = int(avg_mid) if avg_mid.is_integer() else round(avg_mid, 2)
    else:
        median_val = 0

    return {
        "total_ayahs": total,
        "tagged_ayahs": tagged,
        "untagged_ayahs": untagged,
        "coverage_pct": round(100.0 * tagged / total, 2) if total else 0.0,
        "total_tag_mappings": total_mappings,
        "single_citation_mappings": int(row["single_citation_mappings"] or 0),
        "range_citation_mappings": int(row["range_citation_mappings"] or 0),
        "avg_tags_per_tagged_ayah": round(total_mappings / tagged, 2) if tagged else 0.0,
        "avg_tags_per_all_ayahs": round(total_mappings / total, 2) if total else 0.0,
        "median_tags_per_tagged_ayah": median_val,
        "max_tags_on_single_ayah": int(row["max_tags_on_single_ayah"] or 0),
        "max_major_topics_on_single_ayah": int(row["max_major_topics_on_single_ayah"] or 0),
        "total_unique_topics_citing_ayahs": int(citing_topics),
    }


def get_untagged_ayahs(
    surah_number: Optional[int] = None,
    db_path: Optional[str] = None,
    book_id: Optional[str] = BOOK_1_ID,
) -> List[Dict[str, Any]]:
    """Returns all canonical Ayahs with zero topic tags in Mushaf order.

    Defaults to book_id='book_1' (702 Ayahs). Pass book_id='book_2' for Book 2 (49 Ayahs),
    or book_id='all'/None for Ayahs untagged across ALL indexed books (6 Ayahs).
    """
    with _connect(db_path) as conn:
        if _is_combined_scope(book_id):
            if surah_number is not None:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                    FROM v_ayah_topic_stats_combined
                    WHERE tag_count = 0 AND surah_number = ?
                    ORDER BY surah_number ASC, ayah_number ASC
                """, (surah_number,)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                    FROM v_ayah_topic_stats_combined
                    WHERE tag_count = 0
                    ORDER BY surah_number ASC, ayah_number ASC
                """).fetchall()
        else:
            if surah_number is not None:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                    FROM v_ayah_topic_stats_by_book
                    WHERE book_id = ? AND tag_count = 0 AND surah_number = ?
                    ORDER BY surah_number ASC, ayah_number ASC
                """, (book_id, surah_number)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                    FROM v_ayah_topic_stats_by_book
                    WHERE book_id = ? AND tag_count = 0
                    ORDER BY surah_number ASC, ayah_number ASC
                """, (book_id,)).fetchall()
    return [dict(row) for row in rows]


def get_combined_coverage_summary(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Returns cross-book coverage breakdown (Book 1, Book 2, overlap, and universally untagged Ayahs)."""
    with _connect(db_path) as conn:
        overlap = conn.execute("""
            SELECT
                SUM(CASE WHEN b1.tag_count > 0 AND b2.tag_count > 0 THEN 1 ELSE 0 END) AS both_books,
                SUM(CASE WHEN b1.tag_count > 0 AND b2.tag_count = 0 THEN 1 ELSE 0 END) AS only_book_1,
                SUM(CASE WHEN b1.tag_count = 0 AND b2.tag_count > 0 THEN 1 ELSE 0 END) AS only_book_2,
                SUM(CASE WHEN b1.tag_count = 0 AND b2.tag_count = 0 THEN 1 ELSE 0 END) AS neither_book
            FROM v_ayah_topic_stats_by_book b1
            JOIN v_ayah_topic_stats_by_book b2
              ON b2.surah_number = b1.surah_number
             AND b2.ayah_number = b1.ayah_number
            WHERE b1.book_id = 'book_1' AND b2.book_id = 'book_2'
        """).fetchone()

    return {
        "books": get_books(db_path=db_path),
        "book_1": get_ayah_tag_summary(db_path=db_path, book_id=BOOK_1_ID),
        "book_2": get_ayah_tag_summary(db_path=db_path, book_id=BOOK_2_ID),
        "combined": get_ayah_tag_summary(db_path=db_path, book_id="all"),
        "overlap": {
            "both_books_ayahs": int(overlap["both_books"] or 0),
            "only_book_1_ayahs": int(overlap["only_book_1"] or 0),
            "only_book_2_ayahs": int(overlap["only_book_2"] or 0),
            "neither_book_ayahs": int(overlap["neither_book"] or 0),
        },
        "universally_untagged_ayahs": get_untagged_ayahs(db_path=db_path, book_id="all"),
    }
