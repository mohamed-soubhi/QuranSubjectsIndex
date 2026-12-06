#!/usr/bin/env python3
"""Generates data/quran_ayah_statistics.json with per-Ayah topic tags and
comprehensive statistical summaries across all 6,236 canonical Ayahs.

Follows Marqoom Quranic data standards and riwayah: hafs_an_asim.
"""

import json
import os
import re
import statistics
import sys
from collections import Counter
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.quran_metadata import SURAHS

TOPICS_JSON_PATH = os.path.join(ROOT_DIR, "data", "quran_topics.json")
QURAN_TEXT_PATH = os.path.join(ROOT_DIR, "data", "quran_text_hafs.json")
OUTPUT_JSON_PATH = os.path.join(ROOT_DIR, "data", "quran_ayah_statistics.json")

_LEADING_DASH_RE = re.compile(r"^[\s\-–—]+")
_ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def int_to_ar(n: int) -> str:
    """Converts a non-negative integer to Eastern Arabic numerals."""
    return "".join(_ARABIC_DIGITS[int(d)] for d in str(n))


def strip_leading_dash(text: str) -> str:
    """Strips stray leading dashes and surrounding whitespace from a topic title."""
    cleaned = _LEADING_DASH_RE.sub("", text or "").strip()
    return cleaned or (text or "").strip()


def build_topic_catalog(raw_topics: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    """Builds the hierarchical topic catalog keyed by 1-based topic ID.

    Topic IDs follow the Topic ID Contract: 1-based position in
    data/quran_topics.json's `topics` array.
    """
    current_major = ""
    current_section = ""
    current_topic = ""
    catalog: Dict[int, Dict[str, Any]] = {}

    for tid, item in enumerate(raw_topics, 1):
        level = item.get("level", "subtopic")
        title = (item.get("title") or "").strip()
        page = item.get("page_number")

        if level == "major_topic":
            current_major = title
            current_section = ""
            current_topic = ""
        elif level == "section":
            current_section = title
            current_topic = ""
        elif level == "topic":
            current_topic = title

        parent_topic = current_topic if level == "subtopic" else ""
        section = current_section if level in ("topic", "subtopic") else current_section
        major = current_major
        display_title = strip_leading_dash(title)

        context = ""
        for cand in (parent_topic, section, major):
            cand_clean = strip_leading_dash(cand)
            if cand_clean and cand_clean != display_title and cand != title:
                context = cand_clean
                break

        label = f"{context} › {display_title}" if context else display_title

        catalog[tid] = {
            "id": tid,
            "title": title,
            "display_title": display_title,
            "level": level,
            "page": page,
            "major": major,
            "section": section,
            "parent_topic": parent_topic,
            "label": label,
        }

    return catalog


def disambiguate_labels(topics_by_id: Dict[int, Dict[str, Any]]) -> None:
    """Appends the printed book page to any duplicate labels among citing topics."""
    counts = Counter(t["label"] for t in topics_by_id.values())
    for topic in topics_by_id.values():
        if counts[topic["label"]] > 1:
            pdf_page = topic.get("page")
            printed_page = (pdf_page - 1) if isinstance(pdf_page, int) and pdf_page > 1 else pdf_page
            if printed_page is not None:
                topic["label"] = f"{topic['label']} — ص {int_to_ar(int(printed_page))}"


def generate_ayah_statistics(
    output_path: str = OUTPUT_JSON_PATH,
    topics_path: str = TOPICS_JSON_PATH,
    quran_text_path: str = QURAN_TEXT_PATH,
) -> Dict[str, Any]:
    """Computes Ayah-level topic tags and statistics and writes compact JSON."""
    with open(topics_path, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    with open(quran_text_path, "r", encoding="utf-8") as f:
        quran_text: Dict[str, str] = json.load(f).get("ayahs", {})

    raw_topics = topics_data.get("topics", [])
    full_catalog = build_topic_catalog(raw_topics)

    # Deduplicated (topic_id, surah_number, ayah_number) -> is_range (False wins)
    triple_is_range: Dict[Tuple[int, int, int], bool] = {}

    for tid, item in enumerate(raw_topics, 1):
        for ref in item.get("references", []):
            surah_number = int(ref.get("surah_number"))
            max_ayahs = int(SURAHS.get(surah_number, {}).get("total_ayahs", 0))
            for a_spec in ref.get("ayahs", []):
                if isinstance(a_spec, list) and len(a_spec) == 2:
                    from_a, to_a = int(a_spec[0]), int(a_spec[1])
                    is_range = True
                else:
                    from_a = to_a = int(a_spec)
                    is_range = False

                for a_num in range(from_a, to_a + 1):
                    if max_ayahs > 0 and a_num > max_ayahs:
                        continue  # Skip documented printed erratum (e.g. 77:78)
                    key = f"{surah_number}:{a_num}"
                    if key not in quran_text:
                        continue
                    triple = (tid, surah_number, a_num)
                    if triple in triple_is_range:
                        # Single citation wins over range citation
                        triple_is_range[triple] = triple_is_range[triple] and is_range
                    else:
                        triple_is_range[triple] = is_range

    # Group per Ayah and per citing topic
    ayah_topic_pairs: Dict[Tuple[int, int], List[Tuple[int, bool]]] = {}
    citing_topic_ids = set()

    for (tid, surah_number, a_num), is_range in triple_is_range.items():
        citing_topic_ids.add(tid)
        ayah_topic_pairs.setdefault((surah_number, a_num), []).append((tid, is_range))

    # Build citing topics dictionary and ensure unique labels
    citing_topics: Dict[int, Dict[str, Any]] = {
        tid: dict(full_catalog[tid]) for tid in sorted(citing_topic_ids)
    }
    disambiguate_labels(citing_topics)

    # Build per-Ayah compact records in Mushaf order
    ayahs_map: Dict[str, Dict[str, Any]] = {}
    surah_accum: Dict[int, Dict[str, Any]] = {
        s_num: {
            "tagged_ayahs": 0,
            "total_tags": 0,
            "max_tags": 0,
            "top_ayah_key": "",
            "top_sort_key": (-1, -1, 0),
        }
        for s_num in range(1, 115)
    }
    major_accum: Dict[str, Dict[str, Any]] = {}

    total_single_mappings = 0
    total_range_mappings = 0

    for (surah_number, a_num) in sorted(ayah_topic_pairs.keys()):
        pairs = ayah_topic_pairs[(surah_number, a_num)]
        pairs.sort(key=lambda p: (citing_topics[p[0]]["page"] or 0, p[0]))

        t_ids = [p[0] for p in pairs]
        s_count = sum(1 for _, is_r in pairs if not is_r)
        r_count = len(pairs) - s_count
        majors = {citing_topics[tid]["major"] for tid in t_ids if citing_topics[tid]["major"]}
        m_count = len(majors)

        key = f"{surah_number}:{a_num}"
        ayahs_map[key] = {
            "t": t_ids,
            "s": s_count,
            "r": r_count,
            "m": m_count,
        }

        total_single_mappings += s_count
        total_range_mappings += r_count

        # Update Surah accumulator
        sa = surah_accum[surah_number]
        sa["tagged_ayahs"] += 1
        sa["total_tags"] += len(t_ids)
        cand_sort = (len(t_ids), m_count, -a_num)
        if cand_sort > sa["top_sort_key"]:
            sa["top_sort_key"] = cand_sort
            sa["max_tags"] = len(t_ids)
            sa["top_ayah_key"] = key

        # Update Major Topic accumulator
        for tid in t_ids:
            major = citing_topics[tid]["major"]
            if not major:
                continue
            ma = major_accum.setdefault(major, {"topics": set(), "ayahs": set(), "mappings": 0})
            ma["topics"].add(tid)
            ma["ayahs"].add(key)
            ma["mappings"] += 1

    # Build list of untagged Ayahs in Mushaf order (all canonical Ayahs with 0 tags)
    untagged_ayahs_list: List[str] = []
    for s_num in range(1, 115):
        s_total = int(SURAHS[s_num]["total_ayahs"])
        for a_num in range(1, s_total + 1):
            key = f"{s_num}:{a_num}"
            if key in quran_text and key not in ayahs_map:
                untagged_ayahs_list.append(key)

    total_ayahs = len(quran_text)
    tagged_ayahs = len(ayahs_map)
    untagged_ayahs = len(untagged_ayahs_list)
    total_tag_mappings = total_single_mappings + total_range_mappings

    tag_counts_list = [len(v["t"]) for v in ayahs_map.values()]
    max_tags = max(tag_counts_list) if tag_counts_list else 0
    max_majors = max((v["m"] for v in ayahs_map.values()), default=0)
    median_raw = statistics.median(tag_counts_list) if tag_counts_list else 0
    median_tags: Any = int(median_raw) if float(median_raw).is_integer() else round(float(median_raw), 2)

    # Continuous distribution 0..max_tags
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

    # Rankings (store key + ranking fields; clients resolve details via ayahs[key])
    ayah_items = []
    for key, rec in ayahs_map.items():
        s_str, a_str = key.split(":")
        ayah_items.append((key, int(s_str), int(a_str), len(rec["t"]), rec["m"]))

    top_by_tags = sorted(ayah_items, key=lambda x: (-x[3], -x[4], x[1], x[2]))[:100]
    top_ayahs = [
        {
            "rank": rank,
            "key": item[0],
            "tag_count": item[3],
            "major_topic_count": item[4],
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
        }
        for rank, item in enumerate(top_by_majors, 1)
    ]

    # Surah stats (all 114 Surahs)
    surah_stats: List[Dict[str, Any]] = []
    for s_num in range(1, 115):
        s_total = int(SURAHS[s_num]["total_ayahs"])
        sa = surah_accum[s_num]
        s_tagged = sa["tagged_ayahs"]
        surah_stats.append({
            "surah_number": s_num,
            "total_ayahs": s_total,
            "tagged_ayahs": s_tagged,
            "untagged_ayahs": s_total - s_tagged,
            "coverage_pct": round(100.0 * s_tagged / s_total, 2) if s_total else 0.0,
            "total_tags": sa["total_tags"],
            "avg_tags_per_ayah": round(sa["total_tags"] / s_total, 2) if s_total else 0.0,
            "max_tags_in_surah": sa["max_tags"],
            "top_ayah_key": sa["top_ayah_key"],
        })

    # Major topic stats
    major_topic_stats = sorted(
        [
            {
                "title": title,
                "topic_count": len(info["topics"]),
                "unique_ayahs": len(info["ayahs"]),
                "total_mappings": info["mappings"],
            }
            for title, info in major_accum.items()
        ],
        key=lambda x: (-x["total_mappings"], -x["unique_ayahs"], x["title"]),
    )

    dataset: Dict[str, Any] = {
        "schema": "quranic-ayah-statistics-v1",
        "riwayah": "hafs_an_asim",
        "metadata": {
            "title": "إحصائيات ووسوم مواضيع الآيات القرآنية",
            "title_en": "Quranic Ayah Topic Tags & Statistics",
            "version": "2.0.0",
            "kufi_total_ayahs": total_ayahs,
            "total_surahs": 114,
            "source": "فهرس مواضيع القرآن الكريم (Pages 2-49)",
        },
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
            "total_unique_topics_citing_ayahs": len(citing_topics),
        },
        "distribution": distribution,
        "top_ayahs": top_ayahs,
        "top_cross_major_ayahs": top_cross_major_ayahs,
        "surah_stats": surah_stats,
        "major_topic_stats": major_topic_stats,
        "topics": {str(tid): citing_topics[tid] for tid in sorted(citing_topics.keys())},
        "ayahs": ayahs_map,
        "untagged_ayahs": untagged_ayahs_list,
    }

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, separators=(",", ":"))

    file_size_kb = os.path.getsize(output_path) / 1024
    print(f"Generated {output_path} ({file_size_kb:.1f} KB):")
    print(f"  Tagged Ayahs: {tagged_ayahs} / {total_ayahs} ({dataset['summary']['coverage_pct']}%)")
    print(f"  Total Tag Mappings: {total_tag_mappings} (single: {total_single_mappings}, range: {total_range_mappings})")
    print(f"  Citing Topics: {len(citing_topics)}")
    if top_ayahs:
        print(f"  Top Ayah: {top_ayahs[0]['key']} ({top_ayahs[0]['tag_count']} tags, {top_ayahs[0]['major_topic_count']} major topics)")

    return dataset


if __name__ == "__main__":
    generate_ayah_statistics()
