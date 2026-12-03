# QuranSubjectsIndex (فهرس مواضيع القرآن الكريم)

[![Marqoom Standards Compliant](https://img.shields.io/badge/Marqoom-Compliant-0d9488.svg)](https://github.com/marqoom-specs/quranic-terminology-lint)
[![Release](https://img.shields.io/badge/Release-v2.0.0-16a34a.svg)](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases)
[![Itqan Community](https://img.shields.io/badge/Itqan-Community_Page-0f5c4c.svg)](https://community.itqan.dev/d/1040)
[![Coverage](https://img.shields.io/badge/Surahs-114%2F114-blue.svg)](#deliverables--dataset-structure)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

Extraction, structured formatting, multi-model comparative audit, and canonical verification of the comprehensive Quranic Subject Index (*فهرس مواضيع القرآن الكريم*), transforming the printed index into an interactive browser experience and open database (JSON & SQLite) covering 114 Surahs and 6,236 Ayahs.

> 💬 **Project Discussion & Community Page on Itqan:** [https://community.itqan.dev/d/1040](https://community.itqan.dev/d/1040)

[🌐 Arabic README (النسخة العربية الرئيسية)](README.md) • [💬 Itqan Community Page](https://community.itqan.dev/d/1040) • [Arabic Portal](https://mohamed-soubhi.github.io/QuranSubjectsIndex/) • [English Portal](https://mohamed-soubhi.github.io/QuranSubjectsIndex/index_en.html) • [Book-View Reader (AR)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/book.html) • [Book-View Reader (EN)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/book_en.html) • [Statistics Dashboard (AR)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/stats.html) • [Statistics Dashboard (EN)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/stats_en.html) • [Audit Report (AR)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report.html) • [Audit Report (EN)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report_en.html)

---

## Visual Preview (v2.0.0)

### 1. Interactive Portal & Regex Topic Explorer (`index.html`)
![Interactive Portal & Regex Topic Explorer](screenshots/01_home_page.png)

### 2. Comprehensive Statistics Dashboard & Tag Distributions (`stats.html`)
![Comprehensive Statistics Dashboard](screenshots/02_stats_overview.png)

### 3. Highest-Tagged Ayahs & Untagged Ayahs Explorer (`stats.html`)
![Highest-Tagged Ayahs Explorer](screenshots/03_stats_top_ayahs.png)

### 4. Printed Book Replica with Hover Ayah Text & Topic Tags (`book.html`)
![Printed Book Replica with Hover Topic Tags](screenshots/04_book_first_page_with_tags.png)

---

## Key Features & Highlights (v2.0.0)

- **Ayah-Level Topic Tags & Statistical Engine (`data/quran_ayah_statistics.json`, `export_ayah_statistics.py`):**
  - Maps all **5,534** indexed Ayahs (**88.74%** of all 6,236 canonical Ayahs; **52 / 114 Surahs** at 100% coverage) to their disambiguated topic tags across **18,521** mappings and **1,126** citing topics.
  - Ranks the highest-tagged Ayahs (led by **Al-Baqarah 2:177** with **23 topic tags** across 9 Major Topics, and **Al-Ma'idah 5:48** with **19 tags** spanning **11 Major Topics**), computes continuous tag-count distributions, and summarizes all 114 Surahs.
  - Documents and exposes all **702 untagged Ayahs (11.26%)** in `untagged_ayahs` and `stats_en.html?tags=0`, cross-verified with zero overlap against all 4 data sources ([Untagged Ayahs Verification Report](docs/UNTAGGED_AYAHS_VERIFICATION_REPORT.md)) as an open starting point for community contributions toward 100% coverage.
  - Exposes the deduplicating SQLite view `v_ayah_topic_stats` and Python helpers `get_top_tagged_ayahs()`, `get_ayah_tag_summary()`, and `get_untagged_ayahs()` in `src/db.py`.
- **Interactive Ayah Statistics Dashboard (`stats.html` / `stats_en.html`):**
  - Bilingual (Arabic RTL & English LTR) dashboard featuring KPI cards, an interactive tag-count distribution bar chart, Major Topic density bars, a searchable/sortable Ayah tag explorer with direct Book Replica links, and a sortable 114-Surah coverage table.
- **Hover Topic Tags in Book View & Explorer (`assets/ayah-popover.js`, `assets/topic-labels.js`):**
  - Hovering, clicking, or keyboard-activating any Ayah citation in `book.html` / `book_en.html` or `index.html` / `index_en.html` displays the Ayah's RasmUthmani text together with clickable topic tag chips, highlights the current topic (`data-tid`), and navigates in-place across Book View pages without reloading.
- **Complete Ayah Text Integration (`quran_topics_with_ayahs.json`):** 17.54 MB JSON dataset with the full canonical Quranic text (Rasm Uthmani, Hafs 'an 'Asim) embedded into every topic and citation. <!-- terminology: ignore (public prose) -->
- **Relational SQLite Database (`data/quran_topics.db`):** 16.25 MB database featuring:
  - `topic_ayahs` table (18,521 topic-to-ayah mappings).
  - `ayahs_fts` and `topics_fts` full-text indexes (FTS5, trigram tokenizer) over diacritic-free normalized text, for instant substring search in Ayah texts and topic titles. Normalize the query with `src.arabic.normalize_arabic` first, e.g. `SELECT rowid FROM ayahs_fts WHERE ayahs_fts MATCH '"الصلاه"'` (requires SQLite 3.34+).
  - Relational views (`v_topic_ayahs`, `v_topics_summary`, `v_topic_citations`) and strict foreign keys.
- **Regular Expression (Regex) Search Engine:**
  - Dedicated `.* Regex` mode toggle button.
  - Automatic detection of `/pattern/` syntax.
  - Interactive clickable example chips (e.g. `^(Faith|Prayer)`, `(Abraham|Moses)`).
  - Graceful syntax error handling during typing.
- **Direct Interactive Synchronization with Book Replica:**
  - Every topic title and page badge links directly to `book.html` at the exact page (`?page=X&q=topic#page-X`).
  - Auto-scrolls smoothly with fixed navigation offset protection.
  - Glowing orange highlight ring on the target page.
  - Automatic in-book keyword filtering and text highlighting.
- **Instant Offline Ayah Popovers (0ms Latency):** Hover or click any Ayah citation in both the subject explorer and the book replica to view authentic Uthmani text. <!-- terminology: ignore (public prose) -->
- **100% Surah Coverage & 99.991% Canonical Validity:** Verified against the standard Kufic Hafs 'an 'Asim count (6,236 Ayahs).
- **Physical Misprints Documented:** Identified printing errors in the physical source book (e.g. PDF Page 25 / Printed Page 24 Surah 77:78 misprint under topic "أهواله").
- **Root Configuration & SEO Optimization:** Full `sitemap.xml`, `robots.txt`, `.nojekyll`, `404.html`, `favicon.svg`, `site.webmanifest`, Open Graph, Twitter Cards, Geo-SEO, and Schema.org `Dataset` indexing for Google Dataset Search.
- **153 Automated Tests:** Complete test suite passing with `pytest` (database, Ayah statistics, 4-source untagged verification, Python/JS label parity, book generator, and Playwright browser smoke tests).

---

## Deliverables & Dataset Structure

| File | Description |
| :--- | :--- |
| **[`BOOK_27464_1.pdf`](BOOK_27464_1.pdf)** | Original scanned physical book source document (15 MB). |
| **[`index.html`](index.html)** / **[`index_en.html`](index_en.html)** | Interactive web portal (Arabic & English) with regex search, filters, and stat cards. |
| **[`book.html`](book.html)** / **[`book_en.html`](book_en.html)** | Interactive reader (Arabic & English) with on-demand Ayah popovers, topic tag chips, and in-place page/topic jumps. |
| **[`stats.html`](stats.html)** / **[`stats_en.html`](stats_en.html)** | Interactive Ayah Topic Statistics Dashboard (Arabic & English) with rankings, distributions, and 114-Surah coverage table. |
| **[`assets/`](assets)** | JavaScript shared by the Arabic and English pages (`explorer.js`, `book.js`, `stats.js`, `ayah-popover.js`, `topic-labels.js`, `quran-meta.js`); each page keeps only its language strings inline. |
| **[`report.html`](report.html)** / **[`report_en.html`](report_en.html)** | Multi-model extraction and comparative audit report (Arabic & English). |
| **[`data/quran_ayah_statistics.json`](data/quran_ayah_statistics.json)** | Normalized Ayah-level topic tags and statistical summaries across all 6,236 Ayahs (~622 KB). |
| **[`data/quran_topics_with_ayahs.json`](data/quran_topics_with_ayahs.json)** | Complete JSON dataset with authentic embedded Ayah texts (17.54 MB). |
| **[`data/quran_topics.db`](data/quran_topics.db)** | Complete SQLite database with FTS5 search, relational foreign keys, views, and 18,521 topic-ayah records (16.25 MB). |
| **[`data/quran_topics.json`](data/quran_topics.json)** | Golden structured JSON dataset conforming to Marqoom data standards. |
| **[`data/quran_topics_book.json`](data/quran_topics_book.json)** | Book-layout structured JSON (page by page, column by column). |
| **[`data/quran_text_hafs.json`](data/quran_text_hafs.json)** | Complete canonical Quran text (6,236 Ayahs) used for popovers and joins. |
| **[`quran_topics_index.md`](quran_topics_index.md)** | Full Markdown thematic index preserving visual hierarchy and numeric citations. |
| **[`docs/UNTAGGED_AYAHS_VERIFICATION_REPORT.md`](docs/UNTAGGED_AYAHS_VERIFICATION_REPORT.md)** | 4-source cross-verification report confirming all 702 untagged Ayahs are absent from every single citation and range. |
| **[`PROJECT_PRESENTATION.md`](PROJECT_PRESENTATION.md)** | Comprehensive project presentation document and slide deck outline. |

---

## Setup & Local Usage

> The large files (`data/quran_topics.db`, `data/quran_topics_with_ayahs.json` and the PDF) are stored with **Git LFS**:
> - **New clones:** anyone who clones the repo needs [git-lfs](https://git-lfs.com) installed, or should run `git lfs pull` afterwards.
> - **Existing clones:** run `git lfs install` once in every existing clone (then `git lfs pull`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Build or Query SQLite Database:

```bash
# Build database and synchronize JSON with embedded Ayahs
python3 build_db.py

# Query using Python API (src/db.py)
python3 -c "
from src.db import search_topics, search_topic_ayahs
print('Topics matching Ibrahim:', len(search_topics('إبراهيم')))
print('Ayahs matching Prayer:', len(search_topic_ayahs('الصلاة')))
"
```

### Running Automated Tests:

```bash
pytest tests/
```

---

## License & Citation

- **Canonical Riwayah:** Hafs 'an 'Asim according to the standard Kufic count (6,236 Ayahs).
- **Source:** *فهرس مواضيع القرآن الكريم* (Pages 2 to 49 of `BOOK_27464_1.pdf`).
- **License:** Open Data under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
