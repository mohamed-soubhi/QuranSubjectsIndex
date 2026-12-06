#!/usr/bin/env python3
"""Stage 7a — Multi-Book Topic Matching & Candidates Report (الفهرس المجمع).

Reads Book 1 (Fahras) and Book 2 (Mujam) strictly read-only from
data/quran_topics.db (topics + v_topic_ayahs), scores candidate pairs using
normalized Arabic titles, parent paths, and expanded Ayah sets (Jaccard &
containment), and writes:

  - reports/combined_index_candidates.json
  - reports/combined_index_candidates.html

Nothing is merged yet; this report provides the reproducible Stage 7a baseline
and candidate triage dataset for Stage 7b human review.
"""

from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.arabic import normalize_arabic  # noqa: E402

DB_PATH = REPO_ROOT / "data" / "quran_topics.db"
OUT_JSON = REPO_ROOT / "reports" / "combined_index_candidates.json"
OUT_HTML = REPO_ROOT / "reports" / "combined_index_candidates.html"

# Leading numbering, outline labels, and structural prefixes across Book 1 & Book 2
# Applied BEFORE tatweel removal because Book 2 uses tatweel (ـ, U+0640) as its dash separator.
_RAW_ORDINAL_PREFIX_RE = re.compile(
    r"^\s*(?:"
    r"(?:الباب|الفصل)\s+[^\s:：\-–—ـ]+\s*[:：\-–—ـ]+\s*"
    r"|(?:أولاً|أولا|ثانياً|ثانيا|ثالثاً|ثالثا|رابعاً|رابعا|خامساً|خامسا|سادساً|سادسا|سابعاً|سابعا|ثامناً|ثامنا|تاسعاً|تاسعا|عاشراً|عاشرا)\s*[:：\-–—ـ]+\s*"
    r"|\(\s*[0-9٠-٩]+\s*\)\s*[-–—ـ:：.]*\s*"
    r"|[0-9٠-٩]+\s*[-–—ـ:：.)]+\s*"
    r"|[أإآابجدهوزحطيكلمنسعفصقرشتثخذضظغ]ـ?\s*[-–—ـ:：.)]+\s*"
    r"|[-–—•·]+\s*"
    r")+"
)
_PAREN_CROSSREF_RE = re.compile(r"\(\s*(?:انظر|أنظر|راجع|يراجع)[^)]*\)")
_PUNCT_RE = re.compile(r"[:：،,؛;.\-–—()\[\]«»\"'؟?!]+")
_SPACE_RE = re.compile(r"\s+")

_STOPWORDS_BARE = {"في", "من", "الي", "علي", "عن", "مع", "ان", "ما", "لا", "و", "او", "بين", "عند", "بعد", "قبل"}
_KEEP_ARTICLE = {"الله", "لله", "بالله", "والله", "تالله", "فالله", "الذي", "التي", "الذين", "اللاتي", "اللائي"}


def strip_article(word: str) -> str:
    """Removes leading definite article 'ال' (or 'وال' / 'بال' / 'لل') for loose matching."""
    if word in _KEEP_ARTICLE:
        return word
    if len(word) > 3 and word.startswith("ال"):
        return word[2:]
    if len(word) > 4 and word.startswith(("وال", "بال", "كال", "فال")):
        return word[3:]
    if len(word) > 3 and word.startswith("لل"):
        return word[2:]
    return word


def normalize_topic_title(title: str) -> Tuple[str, str, Set[str]]:
    """Returns (norm_exact, norm_bare, bare_tokens) for a printed Arabic topic title."""
    raw = (title or "").strip()
    raw = _PAREN_CROSSREF_RE.sub(" ", raw)
    # Strip numbering/outline prefixes BEFORE normalize_arabic removes tatweel separators
    prev = None
    while prev != raw:
        prev = raw
        raw = _RAW_ORDINAL_PREFIX_RE.sub("", raw).strip()
    norm = normalize_arabic(raw)
    norm = _PUNCT_RE.sub(" ", norm)
    norm_exact = _SPACE_RE.sub(" ", norm).strip()

    bare_words = [strip_article(w) for w in norm_exact.split() if w]
    norm_bare = " ".join(bare_words)
    tokens = {w for w in bare_words if len(w) > 1 and w not in _STOPWORDS_BARE}
    if not tokens:
        tokens = set(bare_words)
    return norm_exact, norm_bare, tokens


def title_similarity(t1: Dict[str, Any], t2: Dict[str, Any]) -> float:
    """Computes title similarity in [0, 1] combining exact bare match, token Jaccard, and sequence ratio."""
    if not t1["norm_bare"] or not t2["norm_bare"]:
        return 0.0
    if t1["norm_exact"] == t2["norm_exact"] or t1["norm_bare"] == t2["norm_bare"]:
        return 1.0
    tok1, tok2 = t1["tokens"], t2["tokens"]
    tok_jacc = len(tok1 & tok2) / len(tok1 | tok2) if (tok1 and tok2) else 0.0
    seq_ratio = SequenceMatcher(None, t1["norm_bare"], t2["norm_bare"]).ratio()
    # Slight boost when one bare title is a clean substring of the other (e.g. "وجوده" vs "وجوده تعالي")
    sub_bonus = 0.0
    if t1["norm_bare"] in t2["norm_bare"] or t2["norm_bare"] in t1["norm_bare"]:
        shorter = min(len(t1["norm_bare"]), len(t2["norm_bare"]))
        if shorter >= 4:
            sub_bonus = 0.78
    return round(max(tok_jacc, seq_ratio, sub_bonus), 4)


def path_similarity(t1: Dict[str, Any], t2: Dict[str, Any]) -> float:
    """Computes parent-path token Jaccard similarity in [0, 1]."""
    p1, p2 = t1["path_tokens"], t2["path_tokens"]
    if not p1 or not p2:
        return 0.0
    return round(len(p1 & p2) / len(p1 | p2), 4)


def load_topics_from_db(db_path: Path = DB_PATH) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Loads Book 1 and Book 2 topics with parent paths and expanded Ayah sets from SQLite."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        ayahs_by_topic: Dict[int, Set[Tuple[int, int]]] = defaultdict(set)
        for row in conn.execute("SELECT topic_id, surah_number, ayah_number FROM v_topic_ayahs"):
            ayahs_by_topic[row["topic_id"]].add((int(row["surah_number"]), int(row["ayah_number"])))

        book1: List[Dict[str, Any]] = []
        book2: List[Dict[str, Any]] = []

        for row in conn.execute(
            "SELECT id, book_id, source_topic_id, title, level, page_number, column, "
            "parent_major, parent_section, depth, path "
            "FROM topics ORDER BY book_id, id"
        ):
            norm_exact, norm_bare, tokens = normalize_topic_title(row["title"])
            path_str = row["path"] or " > ".join(
                p for p in (row["parent_major"], row["parent_section"]) if p
            )
            _, _, path_tokens = normalize_topic_title(path_str)
            ayah_set = ayahs_by_topic.get(row["id"], set())

            rec = {
                "db_id": int(row["id"]),
                "book_id": row["book_id"],
                "source_topic_id": str(row["source_topic_id"]),
                "title": row["title"],
                "level": row["level"],
                "page_number": int(row["page_number"] or 0),
                "column": row["column"] or "",
                "parent_major": row["parent_major"] or "",
                "parent_section": row["parent_section"] or "",
                "path": path_str,
                "norm_exact": norm_exact,
                "norm_bare": norm_bare,
                "tokens": tokens,
                "path_tokens": path_tokens,
                "ayahs": ayah_set,
                "ayah_count": len(ayah_set),
            }
            if row["book_id"] == "book_1":
                book1.append(rec)
            elif row["book_id"] == "book_2":
                book2.append(rec)
        return book1, book2
    finally:
        conn.close()


def _topic_summary(t: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "book_id": t["book_id"],
        "source_topic_id": t["source_topic_id"],
        "title": t["title"],
        "norm_bare": t["norm_bare"],
        "level": t["level"],
        "page_number": t["page_number"],
        "column": t["column"],
        "parent_major": t["parent_major"],
        "parent_section": t["parent_section"],
        "path": t["path"],
        "ayah_count": t["ayah_count"],
    }


def _format_ayah_sample(ayahs: Set[Tuple[int, int]], limit: int = 8) -> List[str]:
    ordered = sorted(ayahs)
    return [f"{s}:{a}" for s, a in ordered[:limit]]


def _internal_repeats(topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_norm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in topics:
        if t["ayah_count"] > 0 and t["norm_bare"]:
            by_norm[t["norm_bare"]].append(t)
    repeats = []
    for norm_bare, items in sorted(by_norm.items()):
        if len(items) > 1:
            repeats.append({
                "norm_bare": norm_bare,
                "count": len(items),
                "topics": [_topic_summary(i) for i in items],
            })
    return repeats


def _compute_bab_to_major_mapping(
    book1: List[Dict[str, Any]],
    book2: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Proposes a Book 2 bab -> Book 1 major_topic alignment using Ayah-set overlap."""
    b1_majors: Dict[str, Set[Tuple[int, int]]] = defaultdict(set)
    for t in book1:
        if t["parent_major"] and t["ayah_count"] > 0:
            b1_majors[t["parent_major"]].update(t["ayahs"])

    b2_babs: Dict[str, Set[Tuple[int, int]]] = defaultdict(set)
    b2_bab_topics: Counter[str] = Counter()
    for t in book2:
        if t["parent_major"] and t["ayah_count"] > 0:
            b2_babs[t["parent_major"]].update(t["ayahs"])
            b2_bab_topics[t["parent_major"]] += 1

    rows = []
    for bab, bab_ayahs in b2_babs.items():
        scored = []
        for major, maj_ayahs in b1_majors.items():
            inter = len(bab_ayahs & maj_ayahs)
            if inter == 0:
                continue
            jacc = inter / len(bab_ayahs | maj_ayahs)
            cov = inter / len(bab_ayahs)
            scored.append({
                "book1_major_topic": major,
                "shared_ayahs": inter,
                "bab_coverage": round(cov, 4),
                "jaccard": round(jacc, 4),
            })
        scored.sort(key=lambda r: (r["jaccard"], r["bab_coverage"]), reverse=True)
        rows.append({
            "book2_bab": bab,
            "citing_topics": b2_bab_topics[bab],
            "unique_ayahs": len(bab_ayahs),
            "suggested_major": scored[0]["book1_major_topic"] if scored else "",
            "top_matches": scored[:3],
        })
    return rows


def compute_candidates(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Runs the Stage 7a matching pipeline and returns the structured report dict."""
    book1, book2 = load_topics_from_db(db_path)
    b1_citing = [t for t in book1 if t["ayah_count"] > 0]
    b2_citing = [t for t in book2 if t["ayah_count"] > 0]

    # Index Book 1 citing topics by normalized bare title and by Ayah for fast candidate lookup
    b1_by_norm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    b1_by_ayah: Dict[Tuple[int, int], List[Dict[str, Any]]] = defaultdict(list)
    for t in b1_citing:
        if t["norm_bare"]:
            b1_by_norm[t["norm_bare"]].append(t)
        for ay in t["ayahs"]:
            b1_by_ayah[ay].append(t)

    # 1. Exact normalized-title metrics & pairs
    exact_title_b2_count = 0
    exact_title_distinct: Set[str] = set()
    same_title_pairs: List[Dict[str, Any]] = []

    for t2 in b2_citing:
        matches = b1_by_norm.get(t2["norm_bare"], [])
        if not matches:
            continue
        exact_title_b2_count += 1
        exact_title_distinct.add(t2["norm_bare"])
        # Evaluate every Book 1 citing topic sharing this bare title
        for t1 in matches:
            inter = t1["ayahs"] & t2["ayahs"]
            union = t1["ayahs"] | t2["ayahs"]
            jacc = len(inter) / len(union) if union else 0.0
            c1 = len(inter) / t1["ayah_count"]
            c2 = len(inter) / t2["ayah_count"]
            psim = path_similarity(t1, t2)
            same_title_pairs.append({
                "b1": t1,
                "b2": t2,
                "shared_count": len(inter),
                "union_count": len(union),
                "ayah_jaccard": round(jacc, 4),
                "containment_b1": round(c1, 4),
                "containment_b2": round(c2, 4),
                "title_sim": 1.0,
                "path_sim": psim,
                "shared_sample": _format_ayah_sample(inter),
                "only_b1_sample": _format_ayah_sample(t1["ayahs"] - t2["ayahs"]),
                "only_b2_sample": _format_ayah_sample(t2["ayahs"] - t1["ayahs"]),
            })

    # 2. Best Ayah-overlap distribution for Book 2 topics with >= 3 Ayahs (reproducing §2)
    b2_3plus_buckets = {"gte_50": 0, "30_to_50": 0, "10_to_30": 0, "lt_10": 0, "total": 0}
    best_b1_for_b2: Dict[str, List[Dict[str, Any]]] = {}

    for t2 in b2_citing:
        # Gather every Book 1 topic sharing >= 1 Ayah with t2
        shared_counts: Counter[int] = Counter()
        b1_lookup: Dict[int, Dict[str, Any]] = {}
        for ay in t2["ayahs"]:
            for t1 in b1_by_ayah.get(ay, ()):
                shared_counts[t1["db_id"]] += 1
                b1_lookup[t1["db_id"]] = t1

        scored_for_t2 = []
        best_jacc = 0.0
        for b1_id, inter_cnt in shared_counts.items():
            t1 = b1_lookup[b1_id]
            union_cnt = t1["ayah_count"] + t2["ayah_count"] - inter_cnt
            jacc = inter_cnt / union_cnt if union_cnt else 0.0
            if jacc > best_jacc:
                best_jacc = jacc
            c1 = inter_cnt / t1["ayah_count"]
            c2 = inter_cnt / t2["ayah_count"]
            tsim = title_similarity(t1, t2)
            psim = path_similarity(t1, t2)
            if jacc >= 0.30 or max(c1, c2) >= 0.75 and inter_cnt >= 2:
                scored_for_t2.append({
                    "b1": t1,
                    "b2": t2,
                    "shared_count": inter_cnt,
                    "union_count": union_cnt,
                    "ayah_jaccard": round(jacc, 4),
                    "containment_b1": round(c1, 4),
                    "containment_b2": round(c2, 4),
                    "title_sim": tsim,
                    "path_sim": psim,
                    "shared_sample": _format_ayah_sample(t1["ayahs"] & t2["ayahs"]),
                    "only_b1_sample": _format_ayah_sample(t1["ayahs"] - t2["ayahs"]),
                    "only_b2_sample": _format_ayah_sample(t2["ayahs"] - t1["ayahs"]),
                })

        if t2["ayah_count"] >= 3:
            b2_3plus_buckets["total"] += 1
            if best_jacc >= 0.50:
                b2_3plus_buckets["gte_50"] += 1
            elif best_jacc >= 0.30:
                b2_3plus_buckets["30_to_50"] += 1
            elif best_jacc >= 0.10:
                b2_3plus_buckets["10_to_30"] += 1
            else:
                b2_3plus_buckets["lt_10"] += 1

        scored_for_t2.sort(
            key=lambda p: (p["ayah_jaccard"], p["title_sim"], p["shared_count"]),
            reverse=True,
        )
        best_b1_for_b2[t2["source_topic_id"]] = scored_for_t2

    # 3. Classify candidate pairs into §4 cases
    cases: Dict[str, List[Dict[str, Any]]] = {
        "same_title_high_agreement": [],
        "same_title_partial_overlap": [],
        "same_title_conflict": [],
        "diff_title_high_overlap": [],
        "one_to_many": [],
        "diff_title_moderate_overlap": [],
    }

    matched_b1_ids: Set[str] = set()
    matched_b2_ids: Set[str] = set()
    seen_pairs: Set[Tuple[str, str]] = set()

    def _serialize_pair(p: Dict[str, Any], case_name: str, suggested_action: str) -> Dict[str, Any]:
        return {
            "case": case_name,
            "suggested_action": suggested_action,
            "book_1": _topic_summary(p["b1"]),
            "book_2": _topic_summary(p["b2"]),
            "scores": {
                "ayah_jaccard": p["ayah_jaccard"],
                "title_sim": p["title_sim"],
                "path_sim": p["path_sim"],
                "containment_b1": p["containment_b1"],
                "containment_b2": p["containment_b2"],
                "shared_ayahs": p["shared_count"],
                "union_ayahs": p["union_count"],
            },
            "samples": {
                "shared": p["shared_sample"],
                "only_book_1": p["only_b1_sample"],
                "only_book_2": p["only_b2_sample"],
            },
        }

    # 3a. Same normalized title pairs (highest priority for classification)
    same_title_pairs.sort(
        key=lambda p: (p["ayah_jaccard"], p["path_sim"], p["shared_count"]),
        reverse=True,
    )
    for p in same_title_pairs:
        key = (p["b1"]["source_topic_id"], p["b2"]["source_topic_id"])
        seen_pairs.add(key)
        if p["ayah_jaccard"] >= 0.80:
            cases["same_title_high_agreement"].append(
                _serialize_pair(p, "same_title_high_agreement", "auto_merge_bulk_confirm")
            )
            matched_b1_ids.add(key[0])
            matched_b2_ids.add(key[1])
        elif p["ayah_jaccard"] >= 0.30:
            cases["same_title_partial_overlap"].append(
                _serialize_pair(p, "same_title_partial_overlap", "merge_with_union")
            )
            matched_b1_ids.add(key[0])
            matched_b2_ids.add(key[1])
        else:
            cases["same_title_conflict"].append(
                _serialize_pair(p, "same_title_conflict", "manual_review_conflict")
            )
            matched_b1_ids.add(key[0])
            matched_b2_ids.add(key[1])

    # 3b. Different-title high overlap, one-to-many, and moderate overlap
    for t2 in b2_citing:
        for p in best_b1_for_b2.get(t2["source_topic_id"], ()):
            key = (p["b1"]["source_topic_id"], p["b2"]["source_topic_id"])
            if key in seen_pairs:
                continue
            max_cont = max(p["containment_b1"], p["containment_b2"])
            # Strong different-title match (alias candidate)
            if p["ayah_jaccard"] >= 0.50 and (
                p["shared_count"] >= 2 or p["title_sim"] >= 0.45 or p["path_sim"] >= 0.30
            ):
                seen_pairs.add(key)
                cases["diff_title_high_overlap"].append(
                    _serialize_pair(p, "diff_title_high_overlap", "merge_with_alias")
                )
                matched_b1_ids.add(key[0])
                matched_b2_ids.add(key[1])
                break
            # One-to-many / subset containment (e.g., 1 Book 1 topic spans multiple Book 2 sub-items)
            if max_cont >= 0.75 and p["shared_count"] >= 2 and p["ayah_jaccard"] < 0.50:
                seen_pairs.add(key)
                cases["one_to_many"].append(
                    _serialize_pair(p, "one_to_many", "review_hierarchy_or_many_to_one")
                )
                matched_b1_ids.add(key[0])
                matched_b2_ids.add(key[1])
                break
            # Moderate overlap (only keep top candidate if neither topic already has a strong match)
            if (
                p["ayah_jaccard"] >= 0.30
                and p["shared_count"] >= 2
                and key[1] not in matched_b2_ids
            ):
                seen_pairs.add(key)
                cases["diff_title_moderate_overlap"].append(
                    _serialize_pair(p, "diff_title_moderate_overlap", "review_candidate")
                )
                matched_b1_ids.add(key[0])
                matched_b2_ids.add(key[1])
                break

    # Sort each bucket cleanly by Ayah Jaccard desc, then shared count desc
    for bucket in cases.values():
        bucket.sort(
            key=lambda x: (
                x["scores"]["ayah_jaccard"],
                x["scores"]["title_sim"],
                x["scores"]["shared_ayahs"],
            ),
            reverse=True,
        )

    book_1_only = [_topic_summary(t) for t in b1_citing if t["source_topic_id"] not in matched_b1_ids]
    book_2_only = [_topic_summary(t) for t in b2_citing if t["source_topic_id"] not in matched_b2_ids]
    b1_repeats = _internal_repeats(book1)
    b2_repeats = _internal_repeats(book2)
    bab_mapping = _compute_bab_to_major_mapping(book1, book2)

    return {
        "schema": "quranic-combined-index-candidates-v1",
        "stage": "7a",
        "riwayah": "hafs_an_asim",
        "total_surahs": 114,
        "total_ayahs": 6236,
        "summary": {
            "book_1_topics_total": len(book1),
            "book_1_topics_citing": len(b1_citing),
            "book_2_topics_total": len(book2),
            "book_2_topics_citing": len(b2_citing),
            "exact_title_matches_b2_topics": exact_title_b2_count,
            "exact_title_distinct_titles": len(exact_title_distinct),
            "book_2_3plus_ayahs_overlap": b2_3plus_buckets,
            "internal_repeats_book_1": len(b1_repeats),
            "internal_repeats_book_2": len(b2_repeats),
            "case_counts": {
                **{k: len(v) for k, v in cases.items()},
                "book_1_only_citing": len(book_1_only),
                "book_2_only_citing": len(book_2_only),
            },
        },
        "bab_to_major_mapping": bab_mapping,
        "cases": cases,
        "internal_repeats": {
            "book_1": b1_repeats,
            "book_2": b2_repeats,
        },
        "single_book_only": {
            "book_1": book_1_only,
            "book_2": book_2_only,
        },
    }


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_html_report(report: Dict[str, Any]) -> str:
    """Renders a clean, dark-mode-ready, filterable HTML candidates report."""
    s = report["summary"]
    cc = s["case_counts"]
    b3 = s["book_2_3plus_ayahs_overlap"]

    case_meta = [
        ("same_title_high_agreement", "تطابق تام (ثقة عالية ≥ 80%)", "دمج مقترح (تأكيد جماعي)", "badge-b2"),
        ("same_title_partial_overlap", "عنوان مطابق وتداخل جزئي (30–80%)", "دمج مع اتحاد الآيات وشارات الكتابين", "badge-b1"),
        ("same_title_conflict", "تعارض عنوان (تداخل < 30%)", "مراجعة يدوية إلزامية (فصل أو دمج بملاحظة)", "badge-warn"),
        ("diff_title_high_overlap", "عنوان مختلف وتداخل عالٍ (≥ 50%)", "دمج مع حفظ العنوان الثاني كاسم بديل", "badge-both"),
        ("one_to_many", "علاقة واحد-إلى-متعدد / احتواء (≥ 75%)", "مراجعة التدرج الهرمي أو الدمج المتعدد", "badge-b1"),
        ("diff_title_moderate_overlap", "عنوان مختلف وتداخل متوسط (30–50%)", "مرشح للمراجعة", "badge-muted"),
    ]

    bab_rows_html = []
    for row in report["bab_to_major_mapping"]:
        alts = " • ".join(
            f"{_esc(m['book1_major_topic'])} ({m['shared_ayahs']} آية / J={m['jaccard']:.2f})"
            for m in row["top_matches"][1:]
        )
        top = row["top_matches"][0] if row["top_matches"] else None
        top_str = (
            f"<strong>{_esc(top['book1_major_topic'])}</strong> "
            f"<span class='score-pill'>{top['shared_ayahs']} آية · {top['bab_coverage']*100:.0f}% · J={top['jaccard']:.2f}</span>"
            if top
            else "—"
        )
        bab_rows_html.append(
            f"<tr>"
            f"<td><strong>{_esc(row['book2_bab'])}</strong><br><small>{row['citing_topics']} موضوعاً · {row['unique_ayahs']} آية</small></td>"
            f"<td>{top_str}</td>"
            f"<td><small>{alts or '—'}</small></td>"
            f"</tr>"
        )

    cards_html = []
    for case_key, case_label, action_label, badge_cls in case_meta:
        items = report["cases"][case_key]
        for idx, item in enumerate(items, 1):
            b1 = item["book_1"]
            b2 = item["book_2"]
            sc = item["scores"]
            smp = item["samples"]
            b1_url = f"../fahras_book.html#page-{b1['page_number']}"
            b2_url = f"../mujam_book.html?page={b2['page_number']}&tid={_esc(b2['source_topic_id'])}"
            search_blob = _esc(f"{b1['title']} {b2['title']} {b1['parent_major']} {b2['parent_major']}".lower())
            shared_str = "، ".join(smp["shared"]) if smp["shared"] else "—"
            b1_only_str = "، ".join(smp["only_book_1"]) if smp["only_book_1"] else "—"
            b2_only_str = "، ".join(smp["only_book_2"]) if smp["only_book_2"] else "—"
            cards_html.append(
                f"<article class='cand-card' data-case='{case_key}' data-search='{search_blob}'>"
                f"<div class='cand-head'>"
                f"<span class='cand-badge {badge_cls}'>{_esc(case_label)}</span>"
                f"<span class='cand-scores'>"
                f"Jaccard <strong>{sc['ayah_jaccard']*100:.0f}%</strong> · "
                f"مشترك <strong>{sc['shared_ayahs']}</strong> / اتحاد {sc['union_ayahs']} · "
                f"عنوان {sc['title_sim']*100:.0f}% · مسار {sc['path_sim']*100:.0f}%"
                f"</span>"
                f"</div>"
                f"<div class='cand-grid'>"
                f"<div class='cand-side b1'>"
                f"<div class='side-label'>📘 الكتاب الأول (الفهرس · #{_esc(b1['source_topic_id'])})</div>"
                f"<div class='side-title'>{_esc(b1['title'])}</div>"
                f"<div class='side-meta'>{_esc(b1['path'] or b1['parent_major'])} · {b1['ayah_count']} آية · "
                f"<a href='{b1_url}' target='_blank' rel='noopener'>ص {b1['page_number']} ↗</a></div>"
                f"</div>"
                f"<div class='cand-side b2'>"
                f"<div class='side-label'>📗 الكتاب الثاني (المعجم · {_esc(b2['source_topic_id'])})</div>"
                f"<div class='side-title'>{_esc(b2['title'])}</div>"
                f"<div class='side-meta'>{_esc(b2['path'] or b2['parent_major'])} · {b2['ayah_count']} آية · "
                f"<a href='{b2_url}' target='_blank' rel='noopener'>ص {b2['page_number']} ↗</a></div>"
                f"</div>"
                f"</div>"
                f"<div class='cand-samples'>"
                f"<span><strong>مشترك:</strong> <code>{_esc(shared_str)}</code></span> "
                f"<span><strong>الفهرس فقط:</strong> <code>{_esc(b1_only_str)}</code></span> "
                f"<span><strong>المعجم فقط:</strong> <code>{_esc(b2_only_str)}</code></span>"
                f"</div>"
                f"</article>"
            )

    filter_btns = [
        f"<button type='button' class='case-btn active' data-filter='all'>الكل ({sum(len(report['cases'][k]) for k, *_ in case_meta)})</button>"
    ]
    for case_key, case_label, _, _ in case_meta:
        filter_btns.append(
            f"<button type='button' class='case-btn' data-filter='{case_key}'>{_esc(case_label)} ({cc[case_key]})</button>"
        )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>تقرير مرشحي الدمج — المرحلة 7a (الفهرس المجمع)</title>
  <meta name="description" content="تقرير المرحلة 7a لمطابقة مواضيع كتابي فهرس مواضيع القرآن ومعجم مواضيع القرآن تمهيداً للمراجعة البشرية وبناء الفهرس المجمع.">
  <link rel="icon" type="image/svg+xml" href="../favicon.svg">
  <link rel="stylesheet" href="../assets/site.css">
  <script src="../assets/theme.js"></script>
  <style>
    body {{
      font-family: var(--font-ui);
      background: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 0 0 3rem;
      line-height: 1.65;
    }}
    .report-hero {{
      background: linear-gradient(135deg, #072622 0%, #0f5c4c 60%, #1d4ed8 100%);
      color: #ffffff;
      padding: 2rem 1.25rem;
      border-bottom: 4px solid var(--accent);
    }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 0 1rem; }}
    .hero-top {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem; }}
    .hero-home {{
      color: #ffffff; text-decoration: none; font-weight: 700; font-size: 0.88rem;
      background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.3);
      padding: 0.35rem 0.85rem; border-radius: 999px;
    }}
    .report-hero h1 {{ font-family: var(--font-quran); font-size: clamp(1.6rem, 3.2vw, 2.25rem); margin: 0.25rem 0 0.5rem; }}
    .report-hero p {{ margin: 0; opacity: 0.94; max-width: 820px; font-size: 0.94rem; }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 0.75rem; margin: 1.4rem 0;
    }}
    .kpi {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
      padding: 0.95rem 1rem; box-shadow: var(--shadow-sm);
    }}
    .kpi-val {{ font-size: 1.6rem; font-weight: 900; color: var(--primary-dark); line-height: 1.2; }}
    .kpi-lbl {{ font-size: 0.82rem; color: var(--text-muted); font-weight: 700; margin-top: 0.25rem; }}
    .panel {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
      padding: 1.25rem; margin-bottom: 1.4rem; box-shadow: var(--shadow-sm);
    }}
    .panel h2 {{ margin: 0 0 0.4rem; font-size: 1.2rem; color: var(--primary-dark); }}
    .panel-sub {{ margin: 0 0 1rem; font-size: 0.88rem; color: var(--text-muted); }}
    .map-table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    .map-table th, .map-table td {{ border: 1px solid var(--border); padding: 0.55rem 0.7rem; text-align: right; vertical-align: top; }}
    .map-table th {{ background: var(--surface-alt); font-weight: 800; }}
    .score-pill {{
      display: inline-block; font-size: 0.78rem; padding: 0.1rem 0.5rem; border-radius: 999px;
      background: var(--b1-bg); color: var(--primary-dark); border: 1px solid var(--b1-border);
      margin-inline-start: 0.35rem;
    }}
    .filter-bar {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.85rem; }}
    .case-btn {{
      font-family: var(--font-ui); font-size: 0.82rem; font-weight: 700;
      padding: 0.4rem 0.8rem; border-radius: 999px; cursor: pointer;
      border: 1px solid var(--border); background: var(--surface-alt); color: var(--text);
    }}
    .case-btn.active {{ background: #0f5c4c; border-color: #0f5c4c; color: #ffffff; }}
    .search-box {{
      width: 100%; max-width: 460px; padding: 0.55rem 0.85rem; border-radius: 10px;
      border: 1px solid var(--border); background: var(--surface-alt); color: var(--text);
      font-family: var(--font-ui); font-size: 0.9rem; margin-bottom: 0.9rem;
    }}
    .cand-card {{
      border: 1px solid var(--border); border-radius: 12px; padding: 0.9rem 1rem;
      margin-bottom: 0.75rem; background: var(--surface);
    }}
    .cand-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; margin-bottom: 0.65rem; }}
    .cand-badge {{ font-size: 0.78rem; font-weight: 800; padding: 0.18rem 0.65rem; border-radius: 999px; }}
    .badge-b2 {{ background: var(--b2-bg); color: var(--b2-color); border: 1px solid var(--b2-border); }}
    .badge-b1 {{ background: var(--b1-bg); color: var(--primary-dark); border: 1px solid var(--b1-border); }}
    .badge-both {{ background: var(--combined-bg); color: var(--combined-color); border: 1px solid var(--combined-border); }}
    .badge-warn {{ background: rgba(234, 88, 12, 0.14); color: var(--accent); border: 1px solid rgba(234, 88, 12, 0.35); }}
    .badge-muted {{ background: var(--surface-alt); color: var(--text-muted); border: 1px solid var(--border); }}
    .cand-scores {{ font-size: 0.8rem; color: var(--text-muted); }}
    .cand-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }}
    @media (max-width: 680px) {{ .cand-grid {{ grid-template-columns: 1fr; }} }}
    .cand-side {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 10px; padding: 0.65rem 0.8rem; }}
    .side-label {{ font-size: 0.76rem; font-weight: 800; color: var(--text-muted); margin-bottom: 0.2rem; }}
    .side-title {{ font-family: var(--font-quran); font-size: 1.12rem; font-weight: 700; margin-bottom: 0.25rem; }}
    .side-meta {{ font-size: 0.8rem; color: var(--text-muted); }}
    .side-meta a {{ color: var(--primary-dark); font-weight: 700; text-decoration: none; }}
    .cand-samples {{
      margin-top: 0.55rem; padding-top: 0.5rem; border-top: 1px dashed var(--border);
      font-size: 0.78rem; color: var(--text-muted); display: flex; flex-wrap: wrap; gap: 0.75rem;
    }}
    .cand-samples code {{ direction: ltr; display: inline-block; padding: 0.05rem 0.35rem; border-radius: 4px; background: var(--surface-alt); }}
    .count-note {{ font-size: 0.85rem; font-weight: 700; color: var(--text-muted); margin-bottom: 0.75rem; }}
  </style>
</head>
<body>
  <header class="report-hero">
    <div class="wrap">
      <div class="hero-top">
        <a class="hero-home" href="../index.html">← العودة للبوابة الرئيسية</a>
        <a class="hero-home" href="combined_index_candidates.json" download>⬇ تحميل البيانات الخام (JSON)</a>
      </div>
      <h1>تقرير مرشحي الدمج — المرحلة 7a (الفهرس المجمع)</h1>
      <p>
        قياس آلي حتمي لتطابق المواضيع وتداخل الآيات وتعارضات العناوين بين <strong>فهرس مواضيع القرآن الكريم</strong> (١,٢٩٢ موضوعاً) و<strong>معجم مواضيع القرآن الكريم</strong> (٨٦٨ موضوعاً) دون تعديل أي كتاب، تمهيداً للمراجعة البشرية في المرحلة 7b.
      </p>
    </div>
  </header>

  <main class="wrap">
    <section class="kpi-grid" aria-label="ملخص القياس">
      <div class="kpi"><div class="kpi-val">{cc['same_title_high_agreement']}</div><div class="kpi-lbl">تطابق تام (عنوان + Jaccard ≥ 80%)</div></div>
      <div class="kpi"><div class="kpi-val">{cc['same_title_partial_overlap']}</div><div class="kpi-lbl">عنوان مطابق وتداخل جزئي (30–80%)</div></div>
      <div class="kpi"><div class="kpi-val">{cc['same_title_conflict']}</div><div class="kpi-lbl">تعارض عنوان (تداخل &lt; 30% · مراجعة يدوية)</div></div>
      <div class="kpi"><div class="kpi-val">{cc['diff_title_high_overlap']}</div><div class="kpi-lbl">عنوان مختلف وتداخل عالٍ (≥ 50% · اسم بديل)</div></div>
      <div class="kpi"><div class="kpi-val">{cc['one_to_many']}</div><div class="kpi-lbl">علاقة واحد-إلى-متعدد / احتواء (≥ 75%)</div></div>
      <div class="kpi"><div class="kpi-val">{s['exact_title_matches_b2_topics']} ({s['exact_title_distinct_titles']})</div><div class="kpi-lbl">مواضيع المعجم المطابقة عنواناً (عناوين فريدة)</div></div>
      <div class="kpi"><div class="kpi-val">{b3['gte_50']} / {b3['total']}</div><div class="kpi-lbl">مواضيع المعجم (≥3 آيات) بتداخل ≥ 50%</div></div>
      <div class="kpi"><div class="kpi-val">{s['internal_repeats_book_1']} / {s['internal_repeats_book_2']}</div><div class="kpi-lbl">عناوين متكررة داخل الفهرس / داخل المعجم</div></div>
    </section>

    <section class="panel">
      <h2>🌳 مقترح مواءمة أبواب المعجم الـ ١٤ مع الأبواب الرئيسية الـ ١٥ للفهرس</h2>
      <p class="panel-sub">محسوب تلقائياً بناءً على تداخل مجموعات الآيات بين كل باب في الكتاب الثاني والأبواب الرئيسية للكتاب الأول (للمراجعة والاعتماد في المرحلة 7b).</p>
      <div class="table-scroll">
        <table class="map-table">
          <thead>
            <tr>
              <th>باب الكتاب الثاني (المعجم)</th>
              <th>الباب الرئيسي المقترح (الكتاب الأول)</th>
              <th>البدائل الأقرب</th>
            </tr>
          </thead>
          <tbody>
            {"".join(bab_rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <h2>🔍 استعراض جميع أزواج المرشحين والتعارضات</h2>
      <p class="panel-sub">مواضيع الكتاب الأول المنفردة: <strong>{cc['book_1_only_citing']}</strong> · مواضيع الكتاب الثاني المنفردة: <strong>{cc['book_2_only_citing']}</strong> (تُحفظ كما هي مع شارة كتاب واحد).</p>
      <div class="filter-bar" id="caseFilters">
        {"".join(filter_btns)}
      </div>
      <input type="search" id="candSearch" class="search-box" aria-label="ابحث في عناوين المواضيع أو الأبواب" placeholder="ابحث في عناوين المواضيع أو الأبواب...">
      <div class="count-note" id="visibleCount"></div>
      <div id="candList">
        {"".join(cards_html)}
      </div>
    </section>
  </main>

  <script>
    (function () {{
      var activeCase = 'all';
      var buttons = Array.prototype.slice.call(document.querySelectorAll('#caseFilters .case-btn'));
      var cards = Array.prototype.slice.call(document.querySelectorAll('#candList .cand-card'));
      var searchInput = document.getElementById('candSearch');
      var countEl = document.getElementById('visibleCount');

      function applyFilter() {{
        var q = (searchInput.value || '').trim().toLowerCase();
        var shown = 0;
        cards.forEach(function (card) {{
          var okCase = activeCase === 'all' || card.getAttribute('data-case') === activeCase;
          var okSearch = !q || (card.getAttribute('data-search') || '').indexOf(q) !== -1;
          var show = okCase && okSearch;
          card.style.display = show ? '' : 'none';
          if (show) shown += 1;
        }});
        countEl.textContent = 'يعرض ' + shown + ' من أصل ' + cards.length + ' زوج مرشح';
      }}

      buttons.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activeCase = btn.getAttribute('data-filter');
          buttons.forEach(function (b) {{ b.classList.toggle('active', b === btn); }});
          applyFilter();
        }});
      }});
      searchInput.addEventListener('input', applyFilter);
      applyFilter();
    }})();
  </script>
</body>
</html>
"""


def main() -> int:
    report = compute_candidates(DB_PATH)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_HTML.write_text(render_html_report(report), encoding="utf-8")

    s = report["summary"]
    cc = s["case_counts"]
    b3 = s["book_2_3plus_ayahs_overlap"]
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")
    print("Stage 7a Summary:")
    print(f"  Book 1: {s['book_1_topics_total']} total ({s['book_1_topics_citing']} citing)")
    print(f"  Book 2: {s['book_2_topics_total']} total ({s['book_2_topics_citing']} citing)")
    print(f"  Exact title matches (Book 2 citing): {s['exact_title_matches_b2_topics']} ({s['exact_title_distinct_titles']} distinct)")
    print(f"  Book 2 (>=3 Ayahs) best Book 1 overlap: >=50%: {b3['gte_50']} / {b3['total']} | 30-50%: {b3['30_to_50']} | 10-30%: {b3['10_to_30']} | <10%: {b3['lt_10']}")
    print(f"  Internal repeats: Book 1={s['internal_repeats_book_1']}, Book 2={s['internal_repeats_book_2']}")
    print("  Case counts:", json.dumps(cc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
