# Untagged Ayahs Range & Cross-Source Verification Report

> **Project:** QuranSubjectsIndex (`فهرس مواضيع القرآن الكريم` — v2.0.0)  
> **Canonical Basis:** `riwayah: hafs_an_asim`, Kufic count (**6,236 Ayahs** across **114 Surahs**)  
> **Source Document:** `BOOK_27464_1.pdf` (Pages 2–49)  
> **Verification Date:** 2026-12-03

---

## 1. Executive Conclusion

**Confirmed:** All **702 untagged Ayahs** (`11.26%` of the Holy Quran) listed in `data/quran_ayah_statistics.json` (`untagged_ayahs`) are **100% absent from every single-Ayah citation and every expanded Ayah range (`from_ayah..to_ayah`)** across all four independent data representations in the repository:

| Verification Source | Total Citation Scope Checked | Inverted Ranges (`from > to`) | Untagged Ayahs Found (Single or Inside Any Range) | Status |
| :--- | :--- | :---: | :---: | :---: |
| `data/quran_topics.json` | All 1,292 topics & 12,696 citation entries | `0` | **`0`** | ✅ Verified |
| `data/quran_topics.db` (`reference_ayahs`) | All 12,696 relational range/single rows | `0` | **`0`** | ✅ Verified |
| `book.html` (`.a-ref` DOM spans) | All 12,702 interactive Ayah spans (11,450 single + 1,252 ranges) | `0` | **`0`** | ✅ Verified |
| `data/quran_topics_book.json` | All 48 book pages & structured blocks | `0` | **`0`** | ✅ Verified |

### Coverage Summary

| Metric | Count | Share of 6,236 Ayahs |
| :--- | ---: | ---: |
| Total canonical Ayahs (Kufic count) | **6,236** | 100.00% |
| Tagged Ayahs (≥ 1 topic tag, single or range) | **5,534** | 88.74% |
| Untagged Ayahs (0 topic tags anywhere) | **702** | 11.26% |
| Surahs with **100% Ayah coverage** (0 untagged) | **52 / 114** | 45.61% of Surahs |
| Surahs with ≥ 1 untagged Ayah | **62 / 114** | 54.39% of Surahs |

---

## 2. Verification Methodology

To guarantee that no Ayah was falsely marked as untagged due to unexpanded ranges, inverted range bounds, or divergence between the golden JSON and the rendered book replica:

1. **Full Range Expansion Check (`data/quran_topics.json`):** Every `[from_ayah, to_ayah]` list citation was expanded inclusively across `range(min(from, to), max(from, to) + 1)` and intersected with `untagged_ayahs`. Result: **0 inverted ranges, 0 overlaps**.
2. **Relational SQL Range Check (`data/quran_topics.db`):** Every untagged `(surah_number, ayah_number)` pair was tested against `reference_ayahs` via `MIN(from_ayah, to_ayah) <= ayah_number AND MAX(from_ayah, to_ayah) >= ayah_number`. Result: **0 inverted ranges, 0 overlaps**.
3. **Book Replica HTML Cross-Check (`book.html`):** All 12,702 `<span class="a-ref" data-s="..." data-from="..." data-to="...">` elements were parsed and expanded across every range. Result: **0 inverted ranges, 0 overlaps**.
4. **Book-Layout JSON Cross-Check (`data/quran_topics_book.json`):** All `citations[].ayah_ranges[]` across all 48 pages were expanded and intersected with `untagged_ayahs`. Result: **0 inverted ranges, 0 overlaps**.
5. **Automated Regression Guard:** Enforced continuously by `test_untagged_ayahs_absent_from_all_ranges_and_book_sources` in `tests/test_ayah_statistics.py`.

---

## 3. Concrete Boundary Inspection (Surah Al-Baqarah)

Inspecting all **6** untagged Ayahs of Surah Al-Baqarah (`2:1`, `2:35`, `2:88`, `2:124`, `2:138`, `2:182`) demonstrates that the printed book's ranges and single citations genuinely step around them:

| Untagged Ayah | Neighboring Citations in Printed Book | Overlapping Ranges |
| :---: | :--- | :---: |
| `2:1` (`الٓمٓ`) | `2:2` (*خشيته جلّ وعلا*, p. 22), `2:2–5` (*التقوى*, p. 30; *حقيقته وتصديقه للكتب الأوائل*, p. 27) | `0` |
| `2:35` | `2:30–34` (*الإيمان بهم*, p. 24), `2:34` (*التكبر*, p. 35) | `0` |
| `2:88` | `2:87` (*الكتب المقدسة*, p. 21), `2:89` (*معرفة أهل الكتاب إياه ﷺ*, p. 14) | `0` |
| `2:124` | `2:123` (*أهواله*, p. 25; *جزاء العمل السيء*, p. 25) | `0` |
| `2:138` | `2:137` (*عصمته وحمايته ﷺ*, p. 14), `2:139` (*الجزاء بالعمل*, p. 25) | `0` |
| `2:182` | `2:181` (*التحذير من تبديلها*, p. 40), `2:183–185` (*وجوب الصيام*, p. 16) | `0` |

---

## 4. Thematic Patterns Among the 702 Untagged Ayahs

1. **Extended Narrative & Dialogue Passages:** The largest concentration of untagged Ayahs occurs in story-rich Surahs where the printed index cites key summary Ayahs rather than every intermediate dialogue line.
2. **Opening Disconnected Letters (*Huruf Muqatta'at*):** Of the 19 Surahs whose Ayah 1 is untagged, **16** are standalone opening-letter Ayahs (e.g., `2:1`, `3:1`, `7:1`, `19:1`, `28:1`, `29:1`, `30:1`, `31:1`, `32:1`, `40:1`, `41:1`, `42:1`, `43:1`, `44:1`, `45:1`, `46:1`).

### Top 20 Surahs by Untagged Ayah Count

| Surah # | Surah Name | Total Ayahs | Tagged | Untagged | Coverage |
| :---: | :--- | ---: | ---: | ---: | ---: |
| 26 | الشعراء (Shuara) | 227 | 125 | **102** | 55.07% |
| 37 | الصافات (Saffat) | 182 | 116 | **66** | 63.74% |
| 12 | يوسف (Yusuf) | 111 | 47 | **64** | 42.34% |
| 20 | طه (Taha) | 135 | 76 | **59** | 56.30% |
| 7 | الأعراف (Araf) | 206 | 162 | **44** | 78.64% |
| 11 | هود (Hud) | 123 | 90 | **33** | 73.17% |
| 21 | الأنبياء (Anbiya) | 112 | 82 | **30** | 73.21% |
| 27 | النمل (Naml) | 93 | 67 | **26** | 72.04% |
| 18 | الكهف (Kahf) | 110 | 92 | **18** | 83.64% |
| 23 | المؤمنون (Muminun) | 118 | 101 | **17** | 85.59% |
| 6 | الأنعام (Anam) | 165 | 150 | **15** | 90.91% |
| 28 | القصص (Qasas) | 88 | 73 | **15** | 82.95% |
| 38 | ص (Sad) | 88 | 73 | **15** | 82.95% |
| 54 | القمر (Qamar) | 55 | 40 | **15** | 72.73% |
| 51 | الذاريات (Dhariyat) | 60 | 46 | **14** | 76.67% |
| 29 | العنكبوت (Ankabut) | 69 | 56 | **13** | 81.16% |
| 79 | النازعات (Naziat) | 46 | 34 | **12** | 73.91% |
| 19 | مريم (Maryam) | 98 | 87 | **11** | 88.78% |
| 10 | يونس (Yunus) | 109 | 99 | **10** | 90.83% |
| 40 | غافر (Ghafir) | 85 | 75 | **10** | 88.24% |

---

## 5. How to Browse & Reproduce

- **Web Dashboard:** Open `stats.html?tags=0` (Arabic) or `stats_en.html?tags=0` (English), click the **`الآيات غير المفهرسة (٧٠٢)` / `Untagged Ayahs (702)`** preset tab, click the **`0`** bar in the distribution chart, or click any count in the **`غير مفهرسة` / `Untagged`** column of the 114-Surah table.
- **JSON Dataset:** Read the `untagged_ayahs` array directly from `data/quran_ayah_statistics.json`.
- **Python API:** Call `src.db.get_untagged_ayahs(surah_number=None)`.
- **Automated Verification Command:**
  ```bash
  pytest tests/test_ayah_statistics.py -v
  ```
