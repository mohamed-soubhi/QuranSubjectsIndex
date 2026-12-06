#!/usr/bin/env python3
"""Generates data/combined_ayah_statistics.json combining Book 1 (فهرس مواضيع القرآن الكريم)
and Book 2 (معجم مواضيع القرآن الكريم) across all 6,236 canonical Ayahs.

Each individual book keeps its own standalone statistics JSON (data/quran_ayah_statistics.json
and data/mujam_ayah_statistics.json); this exporter computes the cross-book
union, overlap, and comparative metrics for combined_stats.html.

Follows Marqoom Quranic data standards and riwayah: hafs_an_asim.
"""

import json
import os
import statistics
import sys
from collections import Counter
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.quran_metadata import SURAHS

BOOK1_STATS_PATH = os.path.join(ROOT_DIR, "data", "quran_ayah_statistics.json")
BOOK2_STATS_PATH = os.path.join(ROOT_DIR, "data", "mujam_ayah_statistics.json")
QURAN_TEXT_PATH = os.path.join(ROOT_DIR, "data", "quran_text_hafs.json")
OUTPUT_JSON_PATH = os.path.join(ROOT_DIR, "data", "combined_ayah_statistics.json")


def generate_combined_statistics(
    output_path: str = OUTPUT_JSON_PATH,
    book1_stats_path: str = BOOK1_STATS_PATH,
    book2_stats_path: str = BOOK2_STATS_PATH,
    quran_text_path: str = QURAN_TEXT_PATH,
) -> Dict[str, Any]:
    """Combines standalone Book 1 and Book 2 statistics JSONs into a unified dataset."""
    with open(book1_stats_path, "r", encoding="utf-8") as f:
        b1 = json.load(f)
    with open(book2_stats_path, "r", encoding="utf-8") as f:
        b2 = json.load(f)
    with open(quran_text_path, "r", encoding="utf-8") as f:
        quran_text: Dict[str, str] = json.load(f).get("ayahs", {})

    # Unified topic catalog keyed by 'b1:<id>' and 'b2:<id>'
    topics_out: Dict[str, Dict[str, Any]] = {}
    for tid_str, t in b1.get("topics", {}).items():
        key = f"b1:{tid_str}"
        major = t.get("major", "")
        topics_out[key] = {
            "id": key,
            "book_id": "book_1",
            "source_id": t["id"],
            "title": t["title"],
            "display_title": t["display_title"],
            "level": t["level"],
            "page": t["page"],
            "major": major,
            "major_key": f"book_1:{major}" if major else "",
            "section": t.get("section", ""),
            "parent_topic": t.get("parent_topic", ""),
            "label": t["label"],
        }

    for tid_str, t in b2.get("topics", {}).items():
        key = f"b2:{tid_str}"
        major = t.get("major", "")
        topics_out[key] = {
            "id": key,
            "book_id": "book_2",
            "source_id": t["id"],
            "title": t["title"],
            "display_title": t["display_title"],
            "level": t["level"],
            "page": t["page"],
            "major": major,
            "major_key": f"book_2:{major}" if major else "",
            "section": t.get("section", ""),
            "parent_topic": t.get("parent_topic", ""),
            "label": t["label"],
        }

    b1_ayahs = b1.get("ayahs", {})
    b2_ayahs = b2.get("ayahs", {})

    ayahs_map: Dict[str, Dict[str, Any]] = {}
    untagged_ayahs_list: List[str] = []

    surah_accum: Dict[int, Dict[str, Any]] = {
        s_num: {
            "b1_tagged": 0,
            "b2_tagged": 0,
            "combined_tagged": 0,
            "total_tags": 0,
            "max_tags": 0,
            "top_ayah_key": "",
            "top_sort_key": (-1, -1, 0),
        }
        for s_num in range(1, 115)
    }

    both_books_ayahs = 0
    only_book_1_ayahs = 0
    only_book_2_ayahs = 0
    total_single_mappings = 0
    total_range_mappings = 0

    for s_num in range(1, 115):
        s_total = int(SURAHS[s_num]["total_ayahs"])
        for a_num in range(1, s_total + 1):
            key = f"{s_num}:{a_num}"
            if key not in quran_text:
                continue
            r1 = b1_ayahs.get(key)
            r2 = b2_ayahs.get(key)
            if not r1 and not r2:
                untagged_ayahs_list.append(key)
                continue

            mask = (1 if r1 else 0) | (2 if r2 else 0)
            if mask == 3:
                both_books_ayahs += 1
            elif mask == 1:
                only_book_1_ayahs += 1
            else:
                only_book_2_ayahs += 1

            t_ids: List[str] = []
            s_count = 0
            r_count = 0
            major_keys = set()

            if r1:
                surah_accum[s_num]["b1_tagged"] += 1
                s_count += int(r1["s"])
                r_count += int(r1["r"])
                for tid in r1["t"]:
                    ck = f"b1:{tid}"
                    t_ids.append(ck)
                    mk = topics_out[ck]["major_key"]
                    if mk:
                        major_keys.add(mk)

            if r2:
                surah_accum[s_num]["b2_tagged"] += 1
                s_count += int(r2["s"])
                r_count += int(r2["r"])
                for tid in r2["t"]:
                    ck = f"b2:{tid}"
                    t_ids.append(ck)
                    mk = topics_out[ck]["major_key"]
                    if mk:
                        major_keys.add(mk)

            m_count = len(major_keys)
            ayahs_map[key] = {
                "t": t_ids,
                "s": s_count,
                "r": r_count,
                "m": m_count,
                "b": mask,  # 1 = book_1 only, 2 = book_2 only, 3 = both books
                "b1": len(r1["t"]) if r1 else 0,
                "b2": len(r2["t"]) if r2 else 0,
            }

            total_single_mappings += s_count
            total_range_mappings += r_count

            sa = surah_accum[s_num]
            sa["combined_tagged"] += 1
            sa["total_tags"] += len(t_ids)
            cand_sort = (len(t_ids), m_count, -a_num)
            if cand_sort > sa["top_sort_key"]:
                sa["top_sort_key"] = cand_sort
                sa["max_tags"] = len(t_ids)
                sa["top_ayah_key"] = key

    total_ayahs = len(quran_text)
    tagged_ayahs = len(ayahs_map)
    untagged_ayahs = len(untagged_ayahs_list)
    total_tag_mappings = total_single_mappings + total_range_mappings

    tag_counts_list = [len(v["t"]) for v in ayahs_map.values()]
    max_tags = max(tag_counts_list) if tag_counts_list else 0
    max_majors = max((v["m"] for v in ayahs_map.values()), default=0)
    median_raw = statistics.median(tag_counts_list) if tag_counts_list else 0
    median_tags: Any = int(median_raw) if float(median_raw).is_integer() else round(float(median_raw), 2)

    freq = Counter(tag_counts_list)
    freq[0] = untagged_ayahs
    distribution = [
        {
            "tag_count": k,
            "ayah_count": freq.get(k, 0),
            "pct": round(100.0 * freq.get(k, 0) / total_ayahs, 2) if total_ayahs else 0.0,
        }
        for k in range(0, max_tags + 1)
    ]

    ayah_items: List[Tuple[str, int, int, int, int, int, int, int]] = []
    for key, rec in ayahs_map.items():
        s_str, a_str = key.split(":")
        book_count = 2 if rec["b"] == 3 else 1
        ayah_items.append((key, int(s_str), int(a_str), len(rec["t"]), rec["m"], book_count, rec["b1"], rec["b2"]))

    top_by_tags = sorted(ayah_items, key=lambda x: (-x[3], -x[4], x[1], x[2]))[:100]
    top_ayahs = [
        {
            "rank": rank,
            "key": item[0],
            "tag_count": item[3],
            "major_topic_count": item[4],
            "book_count": item[5],
            "b1_tags": item[6],
            "b2_tags": item[7],
        }
        for rank, item in enumerate(top_by_tags, 1)
    ]

    top_by_majors = sorted(ayah_items, key=lambda x: (-x[4], -x[3], x[1], x[2]))[:50]
    top_cross_major_ayahs = [
        {
            "rank": rank,
            "key": item[0],
            "major_topic_count": item[4],
            "tag_count": item[3],
            "book_count": item[5],
            "b1_tags": item[6],
            "b2_tags": item[7],
        }
        for rank, item in enumerate(top_by_majors, 1)
    ]

    surah_stats: List[Dict[str, Any]] = []
    for s_num in range(1, 115):
        s_total = int(SURAHS[s_num]["total_ayahs"])
        sa = surah_accum[s_num]
        c_tagged = sa["combined_tagged"]
        surah_stats.append({
            "surah_number": s_num,
            "total_ayahs": s_total,
            "b1_tagged": sa["b1_tagged"],
            "b2_tagged": sa["b2_tagged"],
            "tagged_ayahs": c_tagged,
            "untagged_ayahs": s_total - c_tagged,
            "coverage_pct": round(100.0 * c_tagged / s_total, 2) if s_total else 0.0,
            "total_tags": sa["total_tags"],
            "avg_tags_per_ayah": round(sa["total_tags"] / s_total, 2) if s_total else 0.0,
            "max_tags_in_surah": sa["max_tags"],
            "top_ayah_key": sa["top_ayah_key"],
        })

    # Combine major topic stats preserving book provenance
    major_topic_stats: List[Dict[str, Any]] = []
    for book_id, book_short, src_doc in (
        ("book_1", "الكتاب الأول", b1),
        ("book_2", "الكتاب الثاني", b2),
    ):
        for m in src_doc.get("major_topic_stats", []):
            major_topic_stats.append({
                "key": f"{book_id}:{m['title']}",
                "book_id": book_id,
                "book_label": book_short,
                "title": m["title"],
                "topic_count": m["topic_count"],
                "unique_ayahs": m["unique_ayahs"],
                "total_mappings": m["total_mappings"],
            })
    major_topic_stats.sort(key=lambda x: (-x["total_mappings"], -x["unique_ayahs"], x["key"]))

    b1_sum = b1["summary"]
    b2_sum = b2["summary"]

    # Scholarly quality & cross-book agreement indicators (mapping count alone is not quality)
    from scripts.combined_index.match_topics import compute_candidates as _compute_topic_matches

    db_path = os.path.join(ROOT_DIR, "data", "quran_topics.db")
    cand_report = _compute_topic_matches() if os.path.exists(db_path) else None
    b3 = cand_report["summary"]["book_2_3plus_ayahs_overlap"] if cand_report else {"total": 0, "gte_50": 0}
    cc = cand_report["summary"]["case_counts"] if cand_report else {}
    exact_hi = int(cc.get("same_title_high_agreement", 0))
    partial_ov = int(cc.get("same_title_partial_overlap", 0))
    diff_hi = int(cc.get("diff_title_high_overlap", 0))
    conflicts = int(cc.get("same_title_conflict", 0))
    one_to_many = int(cc.get("one_to_many", 0))

    quality_indicators: Dict[str, Any] = {
        "dual_book_ayah_corroboration": {
            "ayahs": both_books_ayahs,
            "total_ayahs": total_ayahs,
            "pct": round(100.0 * both_books_ayahs / total_ayahs, 2) if total_ayahs else 0.0,
        },
        "single_citation_precision": {
            "combined_single": total_single_mappings,
            "combined_range": total_range_mappings,
            "combined_pct": round(100.0 * total_single_mappings / total_tag_mappings, 2) if total_tag_mappings else 0.0,
            "book_1_pct": round(100.0 * b1_sum["single_citation_mappings"] / b1_sum["total_tag_mappings"], 2) if b1_sum.get("total_tag_mappings") else 0.0,
            "book_2_pct": round(100.0 * b2_sum["single_citation_mappings"] / b2_sum["total_tag_mappings"], 2) if b2_sum.get("total_tag_mappings") else 0.0,
        },
        "cross_book_topic_agreement": {
            "book_2_topics_3plus_total": int(b3.get("total", 0)),
            "book_2_topics_3plus_gte50": int(b3.get("gte_50", 0)),
            "book_2_topics_3plus_gte50_pct": round(100.0 * b3["gte_50"] / b3["total"], 2) if b3.get("total") else 0.0,
            "exact_title_high_agreement": exact_hi,
            "same_title_partial_overlap": partial_ov,
            "diff_title_high_overlap": diff_hi,
            "strong_corroborated_pairs": exact_hi + diff_hi,
            "same_title_conflicts": conflicts,
            "one_to_many_pairs": one_to_many,
        },
        "editorial_transparency": {
            "documented_errata": 31,
            "audited_ocr_fixes": 12,
            "universally_untagged_verified": untagged_ayahs,
        },
    }

    books_summary = [
        {
            "book_id": "book_1",
            "title_ar": "فهرس مواضيع القرآن الكريم",
            "title_en": "Quran Subjects Index (Book 1)",
            "book_html": "fahras_book.html",
            "stats_html": "stats.html",
            "tagged_ayahs": b1_sum["tagged_ayahs"],
            "untagged_ayahs": b1_sum["untagged_ayahs"],
            "coverage_pct": b1_sum["coverage_pct"],
            "total_tag_mappings": b1_sum["total_tag_mappings"],
            "citing_topics": b1_sum["total_unique_topics_citing_ayahs"],
            "major_count": len(b1.get("major_topic_stats", [])),
            "top_ayah_key": b1["top_ayahs"][0]["key"] if b1.get("top_ayahs") else "",
            "top_ayah_tags": b1["top_ayahs"][0]["tag_count"] if b1.get("top_ayahs") else 0,
        },
        {
            "book_id": "book_2",
            "title_ar": "معجم مواضيع القرآن الكريم",
            "title_en": "Lexicon of Quranic Topics (Book 2)",
            "book_html": "mujam_book.html",
            "stats_html": "mujam_stats.html",
            "tagged_ayahs": b2_sum["tagged_ayahs"],
            "untagged_ayahs": b2_sum["untagged_ayahs"],
            "coverage_pct": b2_sum["coverage_pct"],
            "total_tag_mappings": b2_sum["total_tag_mappings"],
            "citing_topics": b2_sum["total_unique_topics_citing_ayahs"],
            "major_count": len(b2.get("major_topic_stats", [])),
            "top_ayah_key": b2["top_ayahs"][0]["key"] if b2.get("top_ayahs") else "",
            "top_ayah_tags": b2["top_ayahs"][0]["tag_count"] if b2.get("top_ayahs") else 0,
        },
    ]

    dataset: Dict[str, Any] = {
        "schema": "quranic-combined-ayah-statistics-v1",
        "riwayah": "hafs_an_asim",
        "metadata": {
            "title": "الإحصائيات المدمجة لمواضيع القرآن الكريم (الكتاب الأول + الكتاب الثاني)",
            "title_en": "Combined Quranic Topics Statistics (Book 1 + Book 2)",
            "version": "1.0.0",
            "kufi_total_ayahs": total_ayahs,
            "total_surahs": 114,
            "total_books": 2,
        },
        "books": books_summary,
        "overlap": {
            "both_books_ayahs": both_books_ayahs,
            "only_book_1_ayahs": only_book_1_ayahs,
            "only_book_2_ayahs": only_book_2_ayahs,
            "neither_book_ayahs": untagged_ayahs,
        },
        "quality_indicators": quality_indicators,
        "summary": {
            "total_ayahs": total_ayahs,
            "tagged_ayahs": tagged_ayahs,
            "untagged_ayahs": untagged_ayahs,
            "coverage_pct": round(100.0 * tagged_ayahs / total_ayahs, 2) if total_ayahs else 0.0,
            "total_tag_mappings": total_tag_mappings,
            "single_citation_mappings": total_single_mappings,
            "range_citation_mappings": total_range_mappings,
            "avg_tags_per_tagged_ayah": round(total_tag_mappings / tagged_ayahs, 2) if tagged_ayahs else 0.0,
            "avg_tags_per_all_ayahs": round(total_tag_mappings / total_ayahs, 2) if total_ayahs else 0.0,
            "median_tags_per_tagged_ayah": median_tags,
            "max_tags_on_single_ayah": max_tags,
            "max_major_topics_on_single_ayah": max_majors,
            "total_unique_topics_citing_ayahs": len(topics_out),
        },
        "distribution": distribution,
        "top_ayahs": top_ayahs,
        "top_cross_major_ayahs": top_cross_major_ayahs,
        "surah_stats": surah_stats,
        "major_topic_stats": major_topic_stats,
        "topics": topics_out,
        "ayahs": ayahs_map,
        "untagged_ayahs": untagged_ayahs_list,
    }

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, separators=(",", ":"))

    file_size_kb = os.path.getsize(output_path) / 1024
    full_surahs = sum(1 for s in surah_stats if s["untagged_ayahs"] == 0)
    print(f"Generated {output_path} ({file_size_kb:.1f} KB):")
    print(f"  Combined Tagged Ayahs: {tagged_ayahs} / {total_ayahs} ({dataset['summary']['coverage_pct']}%)")
    print(f"  Overlap: both={both_books_ayahs}, book_1_only={only_book_1_ayahs}, book_2_only={only_book_2_ayahs}, neither={untagged_ayahs}")
    print(f"  Total Mappings: {total_tag_mappings} across {len(topics_out)} citing topics ({len(major_topic_stats)} major Abwab)")
    print(f"  Surahs at 100% coverage: {full_surahs} / 114")
    if top_ayahs:
        print(f"  Top Combined Ayah: {top_ayahs[0]['key']} ({top_ayahs[0]['tag_count']} tags across {top_ayahs[0]['book_count']} books)")

    return dataset


if __name__ == "__main__":
    generate_combined_statistics()
