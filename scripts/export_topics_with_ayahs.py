#!/usr/bin/env python3
"""Generates data/quran_topics_with_ayahs.json embedding the full Quranic text
(RasmUthmani, Hafs 'an 'Asim) directly into each topic and citation.
"""

import json
import os
import sys
from typing import Any, Dict, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.quran_metadata import SURAHS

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

TOPICS_JSON_PATH = os.path.join(ROOT_DIR, "data", "quran_topics.json")
QURAN_TEXT_PATH = os.path.join(ROOT_DIR, "data", "quran_text_hafs.json")
OUTPUT_JSON_PATH = os.path.join(ROOT_DIR, "data", "quran_topics_with_ayahs.json")


def generate_topics_with_ayahs(output_path: str = OUTPUT_JSON_PATH) -> Dict[str, Any]:
    with open(TOPICS_JSON_PATH, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    with open(QURAN_TEXT_PATH, "r", encoding="utf-8") as f:
        quran_text = json.load(f)["ayahs"]

    enriched_topics: List[Dict[str, Any]] = []
    total_cited_ayahs_count = 0
    total_citations_count = 0

    current_major = ""
    current_section = ""

    for idx, item in enumerate(topics_data.get("topics", []), 1):
        level = item.get("level", "subtopic")
        title = item.get("title", "").strip()
        page = item.get("page_number")
        col = item.get("column")

        if level == "major_topic":
            current_major = title
            current_section = ""
        elif level == "section":
            current_section = title

        topic_entry: Dict[str, Any] = {
            "id": idx,
            "page_number": page,
            "column": col,
            "level": level,
            "title": title,
            "parent_major": current_major,
            "parent_section": current_section,
            "references": []
        }

        topic_ayahs_count = 0

        for ref in item.get("references", []):
            surah_number = int(ref.get("surah_number"))
            surah_meta = SURAHS.get(surah_number, {})
            name_ar = str(surah_meta.get("name", f"سورة {surah_number}"))
            name_en = SURAH_NAMES_EN.get(surah_number, f"Surah {surah_number}")
            max_ayahs = int(surah_meta.get("total_ayahs", 0))

            ref_entry: Dict[str, Any] = {
                "surah_number": surah_number,
                "surah_name_ar": name_ar,
                "surah_name_en": name_en,
                "citations": [],
                "ayah_texts": []
            }

            seen_ayah_numbers = set()

            for a_spec in ref.get("ayahs", []):
                total_citations_count += 1
                if isinstance(a_spec, list) and len(a_spec) == 2:
                    from_a, to_a = int(a_spec[0]), int(a_spec[1])
                    is_range = True
                else:
                    from_a = to_a = int(a_spec)
                    is_range = False

                citation_obj: Dict[str, Any] = {
                    "citation_type": "range" if is_range else "single",
                    "from_ayah": from_a,
                    "to_ayah": to_a,
                    "is_range": is_range,
                    "ayahs": []
                }

                # Check erratum (e.g. 77:78)
                if max_ayahs > 0 and from_a > max_ayahs:
                    citation_obj["is_erratum"] = True
                    citation_obj["erratum_note"] = f"خطأ مطبعي في أصل الكتاب الورقي (سورة {name_ar} تنتهي عند الآية {max_ayahs})"

                for a_num in range(from_a, to_a + 1):
                    key = f"{surah_number}:{a_num}"
                    text = quran_text.get(key)
                    if text:
                        ayah_item = {
                            "ayah_number": a_num,
                            "text": text.strip()
                        }
                        citation_obj["ayahs"].append(ayah_item)
                        if a_num not in seen_ayah_numbers:
                            seen_ayah_numbers.add(a_num)
                            ref_entry["ayah_texts"].append(ayah_item)
                            topic_ayahs_count += 1
                            total_cited_ayahs_count += 1

                ref_entry["citations"].append(citation_obj)

            topic_entry["references"].append(ref_entry)

        topic_entry["total_cited_ayahs"] = topic_ayahs_count
        enriched_topics.append(topic_entry)

    dataset: Dict[str, Any] = {
        "metadata": {
            "title": "فهرس مواضيع القرآن الكريم مع نصوص الآيات الكريمة كاملة",
            "title_en": "Quran Thematic Index with Embedded Canonical Ayah Texts",
            "version": topics_data.get("version", "1.0.2"),
            "riwayah": "hafs_an_asim",
            "script": "RasmUthmani (حفص عن عاصم بالرسم العثماني)",
            "kufi_total_ayahs": 6236,
            "total_surahs_indexed": 114,
            "total_topics": len(enriched_topics),
            "total_citations": total_citations_count,
            "total_cited_ayah_instances": total_cited_ayahs_count,
            "source": "Book Pages 2 to 49 (BOOK_27464_1.pdf)",
            "license": "Open Data - Marqoom Specifications Compliant"
        },
        "topics": enriched_topics
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"Generated {output_path} ({file_size_mb:.2f} MB):")
    print(f"  Topics: {len(enriched_topics)}")
    print(f"  Total Citations: {total_citations_count}")
    print(f"  Total Cited Ayahs: {total_cited_ayahs_count}")

    return dataset


if __name__ == "__main__":
    generate_topics_with_ayahs()
