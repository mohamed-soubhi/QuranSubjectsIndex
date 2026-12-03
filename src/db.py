"""SQLite Database access and query utilities for QuranSubjectsIndex."""

import os
import re
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from src.arabic import normalize_arabic

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quran_topics.db")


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


TOPIC_COLUMNS = "t.id, t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section"
_SURAH_PREFIX = re.compile(r"^سوره\s*")  # "سورة" after normalization


def _like_pattern(text: str) -> str:
    """Wraps text in % wildcards, escaping LIKE metacharacters (use with ESCAPE '\\')."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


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

    with _connect(db_path) as conn:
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
        row = conn.execute(f"SELECT {TOPIC_COLUMNS} FROM topics t WHERE t.id = ?", (topic_id,)).fetchone()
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


def get_topics_by_ayah(surah_number: int, ayah_number: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Finds all topics citing a specific Ayah (either single or inside a range)."""
    with _connect(db_path) as conn:
        rows = conn.execute("""
            SELECT DISTINCT t.id, t.title, t.level, t.page_number, t.column, t.parent_major, t.parent_section,
                            ra.from_ayah, ra.to_ayah, ra.is_range
            FROM reference_ayahs ra
            JOIN topics t ON t.id = ra.topic_id
            WHERE ra.surah_number = ?
              AND ra.from_ayah <= ?
              AND ra.to_ayah >= ?
            ORDER BY t.page_number, t.id
        """, (surah_number, ayah_number, ayah_number)).fetchall()
    return [dict(row) for row in rows]


def get_topic_ayah_texts(topic_id: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all individual Ayahs with authentic text associated with a given topic."""
    with _connect(db_path) as conn:
        rows = conn.execute("""
            SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani,
                   is_range, range_start, range_end
            FROM topic_ayahs
            WHERE topic_id = ?
            ORDER BY surah_number, ayah_number
        """, (topic_id,)).fetchall()
    return [dict(row) for row in rows]


def search_topic_ayahs(query: str, db_path: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Searches the cited Quranic Ayah texts and topic titles.

    Matching is diacritic-insensitive and accepts standard (imla'i) spelling,
    so "الصلاة" or "الصَّلاة" matches the RasmUthmani "ٱلصَّلَوٰةَ" (see src/arabic.py).
    """
    norm_query = normalize_arabic(query)
    if not norm_query:
        return []

    if _use_trigram_index(norm_query):
        # Index lookups in ayahs_fts / topics_fts (see build_db.py)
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
        # Too short for trigrams (or SQLite < 3.34): scan with LIKE
        pattern = _like_pattern(norm_query)
        matching_ids = """
            SELECT ta.id FROM topic_ayahs ta
            JOIN ayahs a ON a.surah_number = ta.surah_number AND a.ayah_number = ta.ayah_number
            WHERE a.text_search LIKE ? ESCAPE '\\' OR ta.topic_title_search LIKE ? ESCAPE '\\'
        """
        params = (pattern, pattern)

    with _connect(db_path) as conn:
        rows = conn.execute(f"""
            SELECT ta.topic_id, ta.topic_title, ta.surah_number, ta.surah_name_ar, ta.ayah_number,
                   ta.text_rasmUthmani, ta.parent_major, ta.parent_section, ta.page_number
            FROM topic_ayahs ta
            WHERE ta.id IN ({matching_ids})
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


def get_database_stats(db_path: Optional[str] = None) -> Dict[str, int]:
    """Returns total counts for topics, references, citations, and ayahs."""
    with _connect(db_path) as conn:
        return {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ["surahs", "topics", "topic_references", "reference_ayahs", "ayahs", "topic_ayahs"]
        }


def get_top_tagged_ayahs(
    limit: int = 50,
    surah_number: Optional[int] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Returns Ayahs ranked by number of distinct citing topics from v_ayah_topic_stats."""
    with _connect(db_path) as conn:
        if surah_number is not None:
            rows = conn.execute("""
                SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                       text_rasmUthmani, tag_count, major_topic_count,
                       single_tag_count, range_tag_count
                FROM v_ayah_topic_stats
                WHERE surah_number = ? AND tag_count > 0
                ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                LIMIT ?
            """, (surah_number, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT surah_number, surah_name_ar, surah_name_en, ayah_number,
                       text_rasmUthmani, tag_count, major_topic_count,
                       single_tag_count, range_tag_count
                FROM v_ayah_topic_stats
                WHERE tag_count > 0
                ORDER BY tag_count DESC, major_topic_count DESC, surah_number ASC, ayah_number ASC
                LIMIT ?
            """, (limit,)).fetchall()
    return [dict(row) for row in rows]


def get_ayah_tag_summary(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Returns global Ayah tagging statistics matching data/quran_ayah_statistics.json."""
    with _connect(db_path) as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total_ayahs,
                   SUM(CASE WHEN tag_count > 0 THEN 1 ELSE 0 END) AS tagged_ayahs,
                   SUM(CASE WHEN tag_count = 0 THEN 1 ELSE 0 END) AS untagged_ayahs,
                   COALESCE(SUM(tag_count), 0) AS total_tag_mappings,
                   COALESCE(SUM(single_tag_count), 0) AS single_citation_mappings,
                   COALESCE(SUM(range_tag_count), 0) AS range_citation_mappings,
                   COALESCE(MAX(tag_count), 0) AS max_tags_on_single_ayah,
                   COALESCE(MAX(major_topic_count), 0) AS max_major_topics_on_single_ayah
            FROM v_ayah_topic_stats
        """).fetchone()
        citing_topics = conn.execute(
            "SELECT COUNT(DISTINCT topic_id) FROM topic_ayahs"
        ).fetchone()[0]
        tagged_counts = [
            r[0] for r in conn.execute(
                "SELECT tag_count FROM v_ayah_topic_stats WHERE tag_count > 0 ORDER BY tag_count"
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
) -> List[Dict[str, Any]]:
    """Returns all canonical Ayahs with zero topic tags in Mushaf order."""
    with _connect(db_path) as conn:
        if surah_number is not None:
            rows = conn.execute("""
                SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                FROM v_ayah_topic_stats
                WHERE tag_count = 0 AND surah_number = ?
                ORDER BY surah_number ASC, ayah_number ASC
            """, (surah_number,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT surah_number, surah_name_ar, surah_name_en, ayah_number, text_rasmUthmani
                FROM v_ayah_topic_stats
                WHERE tag_count = 0
                ORDER BY surah_number ASC, ayah_number ASC
            """).fetchall()
    return [dict(row) for row in rows]
