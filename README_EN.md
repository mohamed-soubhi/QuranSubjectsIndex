# QuranSubjectsIndex (فهارس مواضيع القرآن الكريم)

[![Release](https://img.shields.io/github/v/release/mohamed-soubhi/QuranSubjectsIndex?label=Release&color=1e40af)](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest)
[![Marqoom Standards Compliant](https://img.shields.io/badge/Marqoom-Compliant-0d9488.svg)](https://github.com/marqoom-specs/quranic-terminology-lint)
[![Combined Coverage](https://img.shields.io/badge/Combined_Coverage-6230%2F6236%20(99.90%25)-16a34a.svg)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats_en.html)
[![Itqan Community](https://img.shields.io/badge/Itqan-Community_Page-0f5c4c.svg)](https://community.itqan.dev/d/1040)
[![Surahs](https://img.shields.io/badge/Surahs-114%2F114-blue.svg)](#book-comparison--combined-coverage)
[![Code License: MIT](https://img.shields.io/badge/Code-MIT-lightgrey.svg)](LICENSE)
[![Data License: CC BY 4.0](https://img.shields.io/badge/Data-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

An open-source scholarly digitization, multi-model verification, and unified database project uniting **two printed Quranic thematic index books** in a single searchable web portal and relational multi-book database (**JSON** & **SQLite**), strictly adhering to **Hafs 'an 'Asim** (Kufi count: **114 Surahs / 6,236 Ayahs**) and **Marqoom** Quranic data standards:

1. **📘 Book 1 — *Fahras Mawadi Al-Quran* ([`fahras_book_en.html`](https://mohamed-soubhi.github.io/QuranSubjectsIndex/fahras_book_en.html)):** Printed Mushaf thematic appendix (48 pages, `BOOK_27464_1.pdf`) — **1,292 topics**, **18,521 Ayah links**, **5,534 unique Ayahs covered (88.74%)**.
2. **📗 Book 2 — *Mujam Mawadi Al-Quran* ([`mujam_book_en.html`](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book_en.html)):** Prepared by **Muhammad Fayiz Kamil** and reviewed by **Dr. Ali Abu Al-Khayr** (32 pages appended to *Mu'allim Al-Tajwid* Mushaf) — **868 topics**, **17,676 Ayah links**, **6,187 unique Ayahs covered (99.21%)**, with visually audited documentation of **30 printed-book errata** and **12 OCR/parser fixes**.
3. **🔗 Combined Coverage ([`combined_stats_en.html`](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats_en.html)):** **6,230 of 6,236 Ayahs covered (99.90%)** across **36,197 deduplicated topic–Ayah mappings** and **110 / 114 Surahs at 100% coverage** — leaving only **6 Ayahs** untagged in both books (`4:67`, `5:113`, `34:20`, `38:46`, `38:47`, `38:48`).

> 💬 **Project Discussion on Itqan Community:** [https://community.itqan.dev/d/1040](https://community.itqan.dev/d/1040)
> 📦 **Latest Release:** [Direct Dataset & SQLite Downloads](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest)

### Live Portal Links (GitHub Pages)
- **Unified Multi-Book Explorer:** [Arabic (`index.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/) • [English (`index_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/index_en.html) • [Arabic README (`README.md`)](README.md)
- **Book 1 (*Fahras*):** [Book Reader AR (`fahras_book.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/fahras_book.html) • [Book Reader EN (`fahras_book_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/fahras_book_en.html) • [Statistics AR (`stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/stats.html) • [Statistics EN (`stats_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/stats_en.html) • [Audit Report EN (`report_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report_en.html)
- **Book 2 (*Mujam*):** [Book Reader AR (`mujam_book.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book.html) • [Book Reader EN (`mujam_book_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book_en.html) • [Statistics AR (`mujam_stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_stats.html) • [Statistics EN (`mujam_stats_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_stats_en.html) • [Errata Report AR (`reports/mujam_errata.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/reports/mujam_errata.html) • [Comparison Audit AR (`reports/mujam_audit.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/reports/mujam_audit.html)
- **Combined Analytics:** [Combined Statistics AR (`combined_stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats.html) • [Combined Statistics EN (`combined_stats_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats_en.html)
- **Developers & Open Data Hub:** [Arabic (`developers.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/developers.html) • [English (`developers_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/developers_en.html)

### Key Highlights (`v3.5.0`)
- **Mobile-First Experience:** Swipe-dismissible bottom-sheet Ayah popover, single-column phone book readers with compact `54–64px` pinned top chrome and fixed bottom shortcuts, horizontal mobile stats bars, and collapsible filter drawers.
- **Self-Hosted Fonts & Dark Mode:** 100% self-hosted `woff2` subsets (**Amiri**, **Cairo**, **Inter**) with zero external requests, plus zero-FOUC dark mode that preserves recognisable warm antique cream book pages on a dark reading desk.
- **Slim Multi-Book DB (`13.69 MB`) & Reproducible CI:** Normalized link-only `topic_ayahs` table with `v_topic_ayahs` join view and FTS5 search, clean `scripts/` & `tools/` layout, `scripts/rebuild_all.py --check` drift verification, and **221** automated pytest/Playwright + Marqoom CI checks.

---

## Book Comparison & Combined Coverage

| Metric | 📘 Book 1 (*Fahras*) | 📗 Book 2 (*Mujam*) | 🔗 Combined (Both Books) |
| :--- | :---: | :---: | :---: |
| **Digital Reader** | [`fahras_book_en.html`](fahras_book_en.html) / [`fahras_book.html`](fahras_book.html) | [`mujam_book_en.html`](mujam_book_en.html) / [`mujam_book.html`](mujam_book.html) | Multi-Book Explorer [`index_en.html`](index_en.html) |
| **Standalone Statistics** | [`stats_en.html`](stats_en.html) / [`stats.html`](stats.html) | [`mujam_stats_en.html`](mujam_stats_en.html) / [`mujam_stats.html`](mujam_stats.html) | [`combined_stats_en.html`](combined_stats_en.html) / [`combined_stats.html`](combined_stats.html) |
| **Author / Supervisor** | Printed Mushaf appendix (48 pp.) | Muhammad Fayiz Kamil / Dr. Ali Abu Al-Khayr (32 pp.) | 2 Curated Sources |
| **Topic Nodes (Citing)** | **1,292** (1,126 citing) | **868** (744 citing) | **2,160** (1,870 citing) |
| **Major Chapters** | 15 | 14 | 29 |
| **Deduplicated Ayah Links** | **18,521** | **17,676** | **36,197** |
| **Unique Ayahs (`/ 6,236`)** | **5,534** (88.74%) | **6,187** (99.21%) | **6,230** (**99.90%**) |
| **Untagged Ayahs** | 702 | 49 | **6** |
| **100% Covered Surahs (`/ 114`)** | 52 | 106 | **110** |
| **Most-Tagged Ayah** | Al-Baqarah `2:177` (23 tags) | Al-Baqarah `2:177` (17 tags) | Al-Baqarah `2:177` (**40 tags**) |
| **Documented Printed Errata** | 1 (`77:78`) | 30 topics (39 citations) | **31** |
| **Audited OCR/Parser Fixes** | — | **12 topics** | **12** |

- **Cross-Book Overlap (`6,236` Ayahs):** `5,491` in both books • `696` exclusive to Book 2 (*Mujam*) • `43` exclusive to Book 1 (*Fahras*) • `6` untagged in both (`4:67`, `5:113`, `34:20`, `38:46`, `38:47`, `38:48`).

---

## Animated Interactive Preview (GIF)

### 1. Unified Multi-Book Portal & Explorer (`index.html` / `index_en.html`)
![Animated demo of the unified multi-book portal and explorer](screenshots/01_home_explorer.gif)

### 2. Three-Tab Statistics Suite: Combined, Book 2 & Book 1 (`combined_stats_en.html` • `mujam_stats_en.html` • `stats_en.html`)
![Animated demo of the 3-tab combined and standalone statistics suite](screenshots/02_stats_suite.gif)

### 3. Dual Printed Book Replicas with Ayah Text & Topic Tag Popovers (`mujam_book_en.html` • `fahras_book_en.html`)
![Animated demo of both printed book readers and Ayah popovers](screenshots/03_books_popover.gif)

---

## Unified Multi-Book SQLite Database (`data/quran_topics.db`)

[`data/quran_topics.db`](data/quran_topics.db) stores both books in a single relational schema with foreign keys and **FTS5 (trigram)** search indexes:

- **`books`**: catalog table (`book_1`: `fahras_mawadi`, `book_2`: `mujam_mawadi`) with authors, page counts, and file paths.
- **`surahs`** (114) & **`ayahs`** (6,236 canonical `text_rasmUthmani` + normalized `text_search`).
- **`topics`** (2,160 rows with `book_id` & `source_topic_id`; Book 1 preserves IDs `1..1292`).
- **`topic_references`** (13,878), **`reference_ayahs`** (23,280 with `is_erratum`), **`topic_ayahs`** (36,197 deduplicated links; ids only, and the **`v_topic_ayahs`** view returns each full row with the Ayah text and topic title).
- **`errata`** (31 confirmed printed-book misprints/duplicates) & **`extraction_fixes`** (12 audited OCR/parser fixes).
- **FTS5 virtual tables:** `ayahs_fts` and `topics_fts` (normalize queries via `src.arabic.normalize_arabic`).
- **Analytical views:** `v_books_summary`, `v_topics_summary`, `v_topic_citations`, `v_topic_ayahs`, `v_ayah_topic_stats`, `v_ayah_topic_stats_by_book`, `v_ayah_topic_stats_combined`.

```python
from src.db import get_books, search_topics, get_topics_by_ayah, get_combined_coverage_summary

print(get_books())
print(search_topics("الصلاة", limit=20))            # Both books (55 matches)
print(search_topics("الصلاة", book_id="book_2"))    # Book 2 only (26 matches)
print(get_topics_by_ayah(2, 255))                   # Al-Kursi (2:255) across both books
print(get_combined_coverage_summary()["overlap"])   # 5491 both, 696 book_2, 43 book_1, 6 neither
```

---

## Deliverables & Datasets

| File | Description |
| :--- | :--- |
| [`data/quran_topics.db`](data/quran_topics.db) | Unified multi-book SQLite database (13.69 MB, Git LFS). |
| [`data/quran_topics.json`](data/quran_topics.json) | Book 1 (*Fahras*) Marqoom-compliant JSON dataset. |
| [`data/quran_topics_with_ayahs.json`](data/quran_topics_with_ayahs.json) | Book 1 JSON with full canonical RasmUthmani Ayah texts embedded. |
| [`data/quran_topics_book.json`](data/quran_topics_book.json) | Book 1 page-by-page, column-by-column layout JSON. |
| [`data/quran_ayah_statistics.json`](data/quran_ayah_statistics.json) | Standalone Book 1 Ayah-level topic statistics JSON. |
| [`data/mujam_curated.json`](data/mujam_curated.json) | Curated Book 2 (*Mujam*) JSON with errata and extraction fixes. |
| [`data/mujam_ayah_statistics.json`](data/mujam_ayah_statistics.json) | Standalone Book 2 Ayah-level topic statistics JSON. |
| [`data/quran_topics_index.md`](data/quran_topics_index.md) | Complete curated Markdown edition of Book 1 (*Fahras*). |
| [`data/mujam_curated.md`](data/mujam_curated.md) | Complete curated Markdown edition of Book 2 (*Mujam*). |
| [`reports/COMPARISON_REPORT.md`](reports/COMPARISON_REPORT.md) | Book 1 three-model extraction comparison report (Markdown). |
| [`data/combined_ayah_statistics.json`](data/combined_ayah_statistics.json) | Combined Book 1 + Book 2 statistics & overlap JSON. |
| [`data/quran_text_hafs.json`](data/quran_text_hafs.json) | Canonical Hafs 'an 'Asim Quranic text (6,236 Ayahs). |
| [`BOOK_27464_1.pdf`](BOOK_27464_1.pdf) | Book 1 original scanned PDF (15 MB). |
| [`mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf`](mujam_mawadi_alquran/muallim-tajwid%20%D9%85%D8%B9%D8%AC%D9%85%20%D9%85%D9%88%D8%A7%D8%B6%D9%8A%D8%B9%20%D8%A7%D9%84%D9%82%D8%B1%D8%A3%D9%86.pdf) | Book 2 scanned PDF (6 MB). |
| [`mujam_mawadi_alquran/muallim-tajwid.pdf`](https://github.com/mohamed-soubhi/QuranSubjectsIndex/raw/main/mujam_mawadi_alquran/muallim-tajwid.pdf) | Complete *Mu'allim Al-Tajwid* Mushaf scan (140 MB on GitHub LFS). |

---

## Setup & Local Verification

```bash
pip install -r requirements-dev.txt
git lfs pull --exclude=mujam_mawadi_alquran/muallim-tajwid.pdf

# Rebuild all generated datasets, HTML book pages, and SQLite DB (or verify with --check)
PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check

# Serve locally
python -m http.server 8000

# Build deployable _site/ and run full verification
python scripts/build_site.py
pytest -q
pre-commit run --all-files
```

See the complete end-to-end extraction, curation, build, and publishing runbook in [`docs/PIPELINE.md`](docs/PIPELINE.md), and the Book 3+ onboarding skill in [`.claude/skills/add-index-book/SKILL.md`](.claude/skills/add-index-book/SKILL.md) (build scripts in `scripts/`, Book 1 extraction tools in `tools/`).

---

## Credits, Editorial Policy & Contact

- **Editorial Integrity:** Printed book text is preserved verbatim; visually verified OCR/parser fixes are logged transparently (`extraction_fixes`), and confirmed printed-book misprints & duplicates are preserved with scholarly errata annotations (`errata`).
- **Source Attribution & Contact:**
  - **Book 1 (*Fahras Mawadi Al-Quran*):** Printed Mushaf thematic appendix (`BOOK_27464_1.pdf`, 48 pages).
  - **Book 2 (*Mujam Mawadi Al-Quran*):** Prepared by **Muhammad Fayiz Kamil**, reviewed and introduced by **Dr. Ali Abu Al-Khayr** (appended to *Mu'allim Al-Tajwid* Mushaf).
  - These open digital editions were published for Quranic study after the original authors could not be reached. Authors, rights holders, scholars, and readers are warmly invited to get in touch or submit corrections via [GitHub Issues](https://github.com/mohamed-soubhi/QuranSubjectsIndex/issues).
- **Licensing:** Code & tooling are under the [MIT License](LICENSE); curated datasets & documentation are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
