# QuranSubjectsIndex (فهرس مواضيع القرآن الكريم)

[![Marqoom Standards Compliant](https://img.shields.io/badge/Marqoom-Compliant-0d9488.svg)](https://github.com/marqoom-specs/quranic-terminology-lint)
[![Release](https://img.shields.io/badge/Release-v1.0.6-16a34a.svg)](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases)
[![Coverage](https://img.shields.io/badge/Surahs-114%2F114-blue.svg)](#metrics)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

Extraction, structured formatting, multi-model comparative audit, and canonical verification of the comprehensive Quranic Subject Index (*فهرس مواضيع القرآن الكريم*), covering 114 Surahs and 6,236 Ayahs.

[🌐 Arabic README (النسخة العربية الرئيسية)](README.md) • [Arabic Portal](https://mohamed-soubhi.github.io/QuranSubjectsIndex/) • [English Portal](https://mohamed-soubhi.github.io/QuranSubjectsIndex/index_en.html) • [Book-View Reader (AR)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/book.html) • [Book-View Reader (EN)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/book_en.html) • [Audit Report (AR)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report.html) • [Audit Report (EN)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report_en.html)

---

## Key Features & Highlights (v1.0.6)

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
- **29 Automated Tests:** Complete test suite passing with `pytest`.

---

## Deliverables & Dataset Structure

| File | Description |
| :--- | :--- |
| **[`BOOK_27464_1.pdf`](BOOK_27464_1.pdf)** | Original scanned physical book source document (15 MB). |
| **[`index.html`](index.html)** / **[`index_en.html`](index_en.html)** | Interactive web portal (Arabic & English) with regex search, filters, and stat cards. |
| **[`book.html`](book.html)** / **[`book_en.html`](book_en.html)** | Interactive reader (Arabic & English) with on-demand Ayah popovers and page jumps. |
| **[`assets/`](assets)** | JavaScript shared by the Arabic and English pages (`explorer.js`, `book.js`, `ayah-popover.js`, `quran-meta.js`); each page keeps only its language strings inline. |
| **[`report.html`](report.html)** / **[`report_en.html`](report_en.html)** | Multi-model extraction and comparative audit report (Arabic & English). |
| **[`data/quran_topics_with_ayahs.json`](data/quran_topics_with_ayahs.json)** | Complete JSON dataset with authentic embedded Ayah texts (17.54 MB). |
| **[`data/quran_topics.db`](data/quran_topics.db)** | Complete SQLite database with FTS5 search, relational foreign keys, views, and 18,521 topic-ayah records (16.25 MB). |
| **[`data/quran_topics.json`](data/quran_topics.json)** | Golden structured JSON dataset conforming to Marqoom data standards. |
| **[`data/quran_topics_book.json`](data/quran_topics_book.json)** | Book-layout structured JSON (page by page, column by column). |
| **[`data/quran_text_hafs.json`](data/quran_text_hafs.json)** | Complete canonical Quran text (6,236 Ayahs) used for popovers and joins. |
| **[`quran_topics_index.md`](quran_topics_index.md)** | Full Markdown thematic index preserving visual hierarchy and numeric citations. |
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
