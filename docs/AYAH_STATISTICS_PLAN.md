# Implementation Plan: Ayah Topic Tagging, Statistics Dashboard & Book-View Hover Tags

> **Project:** QuranSubjectsIndex (`فهرس مواضيع القرآن الكريم`)  
> **Scope:** Per-Ayah topic tagging & statistical analysis, JSON dataset export, interactive HTML statistics dashboard, and Book-View hover topic tags  
> **Standards:** Marqoom Quranic Data & Terminology Standards (`riwayah: hafs_an_asim`, Kufic count: 6,236 Ayahs across 114 Surahs)

---

## 1. Requirements Summary

1. **Ayah-Level Statistical Engine & Topic Tags:**
   - Associate every Ayah with all thematic topic tags from the index that cite it (both single-Ayah citations and range citations).
   - Compute comprehensive Ayah statistics, including the **highest-tagged Ayahs** (Ayahs linked to the greatest number of topics), tag-count distribution, Surah coverage & tag density, cross-topic diversity (distinct Major Topics per Ayah), and single vs. range citation breakdowns.
   - Persist the full dataset and precomputed statistics into a structured JSON file (`data/quran_ayah_statistics.json`) and expose matching SQLite views & Python helpers.
2. **New Statistics HTML Page:**
   - Build a dedicated interactive web dashboard (`stats.html` in Arabic RTL and `stats_en.html` in English LTR, backed by shared `assets/stats.js`) that loads `data/quran_ayah_statistics.json` and visualizes all statistics, rankings, distributions, and searchable/filterable per-Ayah tag listings.
3. **Book-View Hover Topic Tags:**
   - In the Book Replica view (`book.html` and `book_en.html`), hovering (or clicking / keyboard-activating) any Ayah reference (`.a-ref`) displays not only the canonical RasmUthmani Ayah text inside `#ayahPopover`, but also the **related topic tags** linked to that Ayah, with clickable navigation to jump directly to any related topic in the book.

---

## 2. Baseline Data Audit (Verified Against `data/quran_topics.db`)

Current metrics verified directly from the project's canonical SQLite database (`data/quran_topics.db`):

| Metric | Verified Value |
| :--- | ---: |
| Total canonical Ayahs (Kufic count) | **6,236** |
| Unique Ayahs with at least 1 topic tag | **5,534** (88.74%) |
| Untagged Ayahs (0 topic tags in printed index) | **702** (11.26%) |
| Total unique `(topic_id, surah_number, ayah_number)` mappings | **18,521** |
| Single-Ayah citation mappings (`is_range = 0`) | **11,451** (61.83%) |
| Range-expanded citation mappings (`is_range = 1`) | **7,070** (38.17%) |
| Duplicate `(topic_id, surah, ayah)` rows in `topic_ayahs` (incl. single + range overlap) | **0** |
| Distinct topics citing at least one Ayah | **1,126** (of 1,292 topics: 15 major, 24 section, 128 topic, 1,125 subtopic) |
| Average tags per tagged Ayah | **3.35** |
| Average tags across all 6,236 Ayahs | **2.97** |
| Median tags per tagged Ayah | **3** |
| Highest tag count on a single Ayah | **23** (`2:177` — Surah Al-Baqarah, Ayah 177) |
| Highest distinct Major Topics on a single Ayah | **11** (`5:48` — Surah Al-Ma'idah, Ayah 48) |
| `.a-ref` spans in `book.html` / `book_en.html` | **12,702** each (11,450 single + 1,252 ranges) |

### Top 10 Most-Tagged Ayahs (Preview)

| Rank | Surah : Ayah | Surah Name | Topic Tags | Distinct Major Topics |
| :---: | :---: | :--- | :---: | :---: |
| 1 | `2:177` | البقرة (Al-Baqarah) | **23** | 9 |
| 2 | `5:48` | المائدة (Al-Ma'idah) | **19** | 11 |
| 3 | `22:5` | الحج (Al-Hajj) | **18** | 5 |
| 4 | `5:6` | المائدة (Al-Ma'idah) | **17** | 5 |
| 5 | `48:29` | الفتح (Al-Fath) | **17** | 5 |
| 6 | `22:78` | الحج (Al-Hajj) | **16** | 5 |
| 7 | `25:63` | الفرقان (Al-Furqan) | **16** | 7 |
| 8 | `2:217` | البقرة (Al-Baqarah) | **15** | 5 |
| 9 | `53:32` | النجم (An-Najm) | **15** | 7 |
| 10 | `4:36` | النساء (An-Nisa) | **14** | 5 |

### Important Data Nuance Discovered: Tag Disambiguation

Many subtopic titles in the printed book are short contextual phrases that rely on their parent heading. **30 titles occur more than once** in `topics`, and **10 of them repeat even within the same `parent_section`**. For example, `2:177` has two topics titled `"الإيمان بهم"` (one under `أولاً: الأنبياء والرسل` on page 17, another under `سابعاً: الملائكة` on page 24), and two titled `"الإحسان"` (page 30 under `العمل`, page 33 under `أولاً: الأخلاق الحميدة`).

Three further quirks affect labels:
- **Empty sections:** many Major Topics have no sections, so `parent_section` is `""` (e.g. most of `2:177`'s tags: `إكرامهم`, `الإحسان`, `التقوى`, `ابن السبيل`).
- **Section- and topic-level citations:** headings above subtopic level cite Ayahs themselves (e.g. id 324 `خامساً :الزكاة والصدقات` is a `section`; id 902 `(٩)- صلة ذوي القربى` is a `topic`). Their own title equals their `parent_section`.
- **Leftover title punctuation:** some titles start with a stray dash (`- الإعتاق`, `- الوفاء بالعهد، والعقد واليمين`).

**Design Solution:**
- Track `major`, `section`, and `parent_topic` (the nearest preceding `topic`-level heading when a `subtopic` falls under one in `data/quran_topics.json`) for every topic in the exported catalog.
- Build a `display_title` by stripping leading dashes/whitespace from `title` (the raw `title` is kept unchanged for search and deep links).
- Build `label` as `<context> › <display_title>`, where `<context>` is the **first non-empty, non-identical** value of `parent_topic` → `section` → `major`. If no context differs from the title (e.g. a section citing Ayahs itself), `label` is just `display_title`.
- If two topics still share the same `label`, append the printed page (`… — ص ٣٣` / `… — p. 33`). A test asserts every `label` is unique.
- Tag chips show `display_title`, falling back to `label` when the `display_title` is not unique among the tags of the Ayah being shown. The full hierarchy goes in the chip's `title` tooltip.

---

## 3. System Architecture & Data Flow

```mermaid
flowchart LR
    A["data/quran_topics.json"] --> C["export_ayah_statistics.py"]
    B["data/quran_text_hafs.json"] --> C
    A --> D["build_db.py"]
    B --> D
    D -->|"triggers export"| C
    D --> E["data/quran_topics.db\n(+ v_ayah_topic_stats)"]
    E --> F["src/db.py\n(Python query API)"]
    C --> G["data/quran_ayah_statistics.json\n(~0.55 MB compact, ~80 KB gzipped)"]
    G --> H["stats.html & stats_en.html\n(assets/stats.js)"]
    B --> H
    G --> I["book.html & book_en.html\n(assets/ayah-popover.js)"]
    B --> I
    A --> J["index.html & index_en.html\n(assets/explorer.js, already loaded)"]
    J -->|"tag provider"| I2["assets/ayah-popover.js"]
    K["export_book_data.py"] -->|"adds data-tid to headings"| I
    A --> K
```

### Topic ID Contract

`topics.id` in SQLite and the `id` used in `data/quran_ayah_statistics.json` (and `data/quran_topics_with_ayahs.json`) are the **1-based position of the topic in `data/quran_topics.json`'s `topics` array**. This holds because `build_db.py` creates a fresh database and inserts topics in file order with `AUTOINCREMENT`, and `export_topics_with_ayahs.py` uses `enumerate(..., 1)`. The exporter, the `data-tid` attributes in the book, and the explorer's tag provider all rely on this, so a test checks that id → title agrees across the DB, the stats JSON and `quran_topics.json`.

### Why One Normalized JSON File Works Best

Measured against `data/quran_topics.db` (compact separators, `ensure_ascii=False`):
- Denormalized (`ayah -> [{id, title, major, section, page}, ...]`) would be **~1.35 MB**.
- **Normalized**: the `topics` dictionary is **~256 KB** and the `ayahs` map **~262 KB**, so about **0.55 MB uncompressed (~80 KB gzipped)** with the aggregates. Dropping the derivable `label` field from `topics` (rebuilding it client-side) would save roughly another 60–70 KB if needed.

Benefits of the normalized design:
1. **No Git LFS needed** — `.gitattributes` only routes `data/quran_topics.db`, `data/quran_topics_with_ayahs.json` and `*.pdf` to LFS; a ~0.55 MB JSON is small enough to commit directly and is served gzipped by GitHub Pages.
2. **Single source of truth** — powers both the new `stats.html` / `stats_en.html` dashboard and the Book View hover popover without duplicating files.
3. **Zero load-time cost** — fetched lazily in the background on `book.html` after `data/quran_text_hafs.json`.

---

## 4. JSON Schema Specification (`data/quran_ayah_statistics.json`)

```json
{
  "schema": "quranic-ayah-statistics-v1",
  "riwayah": "hafs_an_asim",
  "metadata": {
    "title": "إحصائيات ووسوم مواضيع الآيات القرآنية",
    "title_en": "Quranic Ayah Topic Tags & Statistics",
    "version": "1.1.0",
    "kufi_total_ayahs": 6236,
    "total_surahs": 114,
    "source": "فهرس مواضيع القرآن الكريم (Pages 2-49)"
  },
  "summary": {
    "total_ayahs": 6236,
    "tagged_ayahs": 5534,
    "untagged_ayahs": 702,
    "coverage_pct": 88.74,
    "total_tag_mappings": 18521,
    "single_citation_mappings": 11451,
    "range_citation_mappings": 7070,
    "avg_tags_per_tagged_ayah": 3.35,
    "avg_tags_per_all_ayahs": 2.97,
    "median_tags_per_tagged_ayah": 3,
    "max_tags_on_single_ayah": 23,
    "max_major_topics_on_single_ayah": 11,
    "total_unique_topics_citing_ayahs": 1126
  },
  "distribution": [
    { "tag_count": 0, "ayah_count": 702, "pct": 11.26 },
    { "tag_count": 1, "ayah_count": 1041, "pct": 16.69 },
    { "tag_count": 2, "ayah_count": 1242, "pct": 19.92 }
  ],
  "top_ayahs": [
    { "rank": 1, "key": "2:177", "tag_count": 23, "major_topic_count": 9 }
  ],
  "top_cross_major_ayahs": [
    { "rank": 1, "key": "5:48", "major_topic_count": 11, "tag_count": 19 }
  ],
  "surah_stats": [
    {
      "surah_number": 2,
      "total_ayahs": 286,
      "tagged_ayahs": 280,
      "untagged_ayahs": 6,
      "coverage_pct": 97.9,
      "total_tags": 1165,
      "avg_tags_per_ayah": 4.07,
      "max_tags_in_surah": 23,
      "top_ayah_key": "2:177"
    }
  ],
  "major_topic_stats": [
    {
      "title": "أركان الإسلام",
      "topic_count": 320,
      "unique_ayahs": 3694,
      "total_mappings": 6659
    }
  ],
  "topics": {
    "301": {
      "id": 301,
      "title": "الحض عليها",
      "display_title": "الحض عليها",
      "level": "subtopic",
      "page": 15,
      "major": "أركان الإسلام",
      "section": "رابعاً: الصلاة",
      "parent_topic": "",
      "label": "رابعاً: الصلاة › الحض عليها"
    }
  },
  "ayahs": {
    "2:177": {
      "t": [15, 301, 324, 343, 371, 488, 603, 668, 674, 680, 737, 758, 759, 765, 773, 902, 906, 940, 956, 960, 974, 1001, 1146],
      "s": 23,
      "r": 0,
      "m": 9
    }
  }
}
```

> The `surah_stats` and `major_topic_stats` values above illustrate the shape only. The exporter computes the real numbers, and the tests check them against SQLite.

### Field Notes
- `top_ayahs` / `top_cross_major_ayahs` store only the `key` and the ranking fields; clients read topic IDs and single/range counts from `ayahs[key]` (no duplicated `topic_ids` arrays). `surah_number` / `ayah_number` are parsed from `key`.
- `distribution` includes **every bucket from `0` to `max_tags_on_single_ayah`**, with `ayah_count: 0` for empty buckets, so the chart's x-axis is continuous.

### Compact `ayahs` Entry Key Legend
- `t`: ordered array of unique `topic_id`s citing this Ayah (ordered by book `page`, then `id`).
- `s`: count of topics citing this Ayah directly (single-Ayah citation, `is_range = 0`).
- `r`: count of topics citing this Ayah only through a range (`is_range = 1`). Dedup rule: a topic that cites the Ayah both directly and via a range counts as **single** (`s`), so `s + r == len(t)` always.
- `m`: count of distinct `major` categories spanned by this Ayah.
- Note: Canonical Ayah texts are **not** duplicated in this file; client pages resolve text via `data/quran_text_hafs.json` using the `"surah:ayah"` key to keep the file compact and single-sourced.

---

## 5. Detailed Design by Feature

### Feature 1: Statistical Export Pipeline & Database Layer

#### New File: `export_ayah_statistics.py`
- Standalone CLI script (`python export_ayah_statistics.py`) exposing `generate_ayah_statistics(output_path=...)`.
- Reads `data/quran_topics.json`, `data/quran_text_hafs.json`, and `src/quran_metadata.py`.
- Assigns topic IDs by 1-based position in `quran_topics.json` (see **Topic ID Contract**).
- Tracks full topic hierarchy (`major_topic` → `section` → `topic` → `subtopic`) so every topic carries `major`, `section`, `parent_topic`, `display_title`, and a unique `label` built with the rules in §2.
- Expands citations safely while skipping documented printed errata beyond `total_ayahs` (e.g. `77:78`), consistent with `build_db.py` and `export_topics_with_ayahs.py`.
- Deduplicates `(topic_id, surah_number, ayah_number)` triples; a triple is **single** if any citation of it is direct, otherwise **range**.
- Computes:
  - Global summary & coverage metrics (total, tagged, untagged, mean, median, max).
  - Tag-count frequency distribution (`0` through `max_tags`, including empty buckets).
  - Ranked `top_ayahs` (Top 100 by total tags, tie-broken by `major_topic_count DESC`, `surah_number ASC`, `ayah_number ASC`).
  - Ranked `top_cross_major_ayahs` (Top 50 by distinct `major_topic_count DESC`, `tag_count DESC`, then Mushaf order).
  - Per-Surah statistics for all 114 Surahs (`surah_stats`).
  - Per-Major-Topic summary (`major_topic_stats`).
  - `topics` dictionary for the 1,126 citing topics and `ayahs` index for all 5,534 tagged Ayahs.
- Writes deterministic JSON (`ensure_ascii=False`, compact separators `(",", ":")`, sorted keys where order is not meaningful) to `data/quran_ayah_statistics.json`.

#### Updates to `build_db.py` & `src/db.py`
- **`build_db.py`**:
  - Add SQLite view `v_ayah_topic_stats`. It deduplicates triples first, so it applies the same "single wins" rule as the JSON even if duplicate citations appear in the data later:
    ```sql
    CREATE VIEW v_ayah_topic_stats AS
    WITH tagged AS (
        SELECT topic_id, surah_number, ayah_number,
               MAX(parent_major) AS parent_major,
               MIN(is_range) AS is_range          -- 0 if cited directly at least once
        FROM topic_ayahs
        GROUP BY topic_id, surah_number, ayah_number
    )
    SELECT a.surah_number, s.name_ar AS surah_name_ar, s.name_en AS surah_name_en,
           a.ayah_number, a.text_rasmUthmani,
           COUNT(t.topic_id) AS tag_count,
           COUNT(DISTINCT t.parent_major) AS major_topic_count,
           COALESCE(SUM(t.is_range = 0), 0) AS single_tag_count,
           COALESCE(SUM(t.is_range = 1), 0) AS range_tag_count
    FROM ayahs a
    JOIN surahs s ON s.surah_number = a.surah_number
    LEFT JOIN tagged t ON t.surah_number = a.surah_number AND t.ayah_number = a.ayah_number
    GROUP BY a.surah_number, a.ayah_number;
    ```
  - Call `generate_ayah_statistics()` alongside `generate_topics_with_ayahs()` when rebuilding the database so all generated artifacts stay synchronized.
- **`src/db.py`**:
  - Reuse the existing `get_topics_by_ayah(surah_number, ayah_number)` for per-Ayah tag lookups (no new per-Ayah helper).
  - Add `get_top_tagged_ayahs(limit: int = 50, surah_number: Optional[int] = None, db_path: Optional[str] = None)` backed by `v_ayah_topic_stats`.
  - Add `get_ayah_tag_summary(db_path: Optional[str] = None)` returning the same global numbers as the JSON `summary`.

---

### Feature 2: Interactive Ayah Statistics HTML Dashboard (`stats.html` / `stats_en.html`)

#### Visual & Structural Alignment
- Follows the exact visual design system of `index.html`, `book.html`, and `report.html`:
  - Fixed `#0f5c4c` global top navigation bar with responsive hamburger toggle (verified at 375px mobile width).
  - Emerald/teal accent palette (`--primary: #0d9488`, `--accent: #ea580c`), `Amiri` for Quranic text and `Cairo`/`Tajawal` for UI.
  - Full SEO `<meta>`, canonical & `hreflang` links, Open Graph, Schema.org `Dataset`/`WebPage` JSON-LD, favicon, and manifest.
  - Strictly one `<h1>` per page and accessible labels (`aria-label` / `<label>`) on every control.
  - Language strings kept inline (`const STATS_TEXT = { ... }`), all rendering/filtering/chart logic in shared **`assets/stats.js`**.

#### Page Sections & Interactive Controls
1. **Hero Header + Quick Actions**:
   - Title, subtitle, quick link to download `data/quran_ayah_statistics.json`, and jump links to Book View and Explorer.
2. **KPI Summary Cards (6 Cards)**:
   - Tagged Ayahs (`5,534 / 6,236` — `88.74%`)
   - Total Topic Tag Mappings (`18,521`)
   - Average Tags per Tagged Ayah (`3.35`)
   - Most Tagged Ayah (`البقرة 2:177` — `23` tags, clickable to inspect)
   - Broadest Cross-Topic Ayah (`المائدة 5:48` — `11` Major Topics)
   - Untagged Ayahs (`702` — `11.26%`)
3. **Interactive Tag-Count Distribution Chart**:
   - Responsive horizontal/vertical bar chart (pure HTML/CSS/SVG — zero external chart library dependencies, 100% offline-friendly).
   - Shows Ayah count per tag bucket (`0`, `1`, `2`, ..., `23`), including empty buckets.
   - Clicking any bar filters the Ayah Explorer table below to Ayahs with that exact tag count (with an active filter chip to clear).
4. **Top Tagged Ayahs & Full Ayah Tag Explorer**:
   - **Toolbar Controls**:
     - Search input (by Surah name/number, `surah:ayah` like `2:177`, topic tag title, or Ayah text).
     - Surah dropdown (`All 114 Surahs` / specific Surah).
     - Major Topic dropdown (`All 15 Major Topics` / specific Major Topic).
     - Sort selector (`Most Tags`, `Most Major Topics`, `Direct Single Citations`, `Mushaf Order`).
     - Preset tabs: `Top 25`, `Top 100`, `Cross-Topic Leaders`, `All Tagged Ayahs (5,534)` (paginated/load-more in chunks of 30 for smooth performance).
   - **Ayah Stat Card / Row**:
     - Rank badge (`#1`, `#2`, ...) + Surah & Ayah reference badge (`البقرة ٢:١٧٧`).
     - Tag count pill (`23 موضوعاً`) + Major topics count pill (`9 أبواب رئيسية`) + Single/Range indicator.
     - Authentic RasmUthmani Ayah text (loaded from `data/quran_text_hafs.json`).
     - **Interactive Topic Tag Chips** (same label rules as §2):
       - Each chip displays `display_title` (or `label` when ambiguous) with the full hierarchy as a tooltip.
       - Clicking a tag chip navigates to `book.html?page=X&tid=ID#page-X` (or `book_en.html` on the English page), which scrolls to and highlights that exact topic heading (see Feature 3, `data-tid`).
5. **Surah Coverage & Tag Density Table (All 114 Surahs)**:
   - Scrollable responsive table (`.table-scroll`) sortable by Surah number, total Ayahs, tagged Ayahs, coverage %, total tags, avg tags/Ayah, and top Ayah in that Surah.
   - Clicking a Surah filters the Ayah Explorer above to that Surah.
   - Clicking the "Top Ayah" cell opens the Ayah Popover (reusing `assets/ayah-popover.js`).

---

### Feature 3: Book-View Hover Topic Tags (`assets/ayah-popover.js`, `export_book_data.py`, `book.html`, `book_en.html`)

#### Heading IDs in the Generated Book (`export_book_data.py`)
The book headings (`<h3>`, `.sub`, `.section`, `.title`) are plain text taken from `claude-extraction/quran_index.html` (e.g. `<h3>إرادتــه:`, with tatweel and a trailing colon) and carry no topic ID. Matching them to topics by text at runtime would be fragile, and wrong for the 30 repeated titles. Instead:
- `export_book_data.py` adds a `data-tid="<topic id>"` attribute to every topic heading when it generates the book regions. It aligns the headings on each page, in order, with that page's topics from `quran_topics.json`, comparing titles normalized with `src/arabic.py` (no diacritics, tatweel or trailing punctuation).
- The script prints any headings it cannot match, and `tests/test_book_generator.py` asserts that every topic citing an Ayah has exactly one `data-tid` heading in `book.html` and in `book_en.html`.
- This is the one intended change to the generated `<main id="bookPages">` HTML; everything else in the book regions stays the same.
- `assets/book.js` `initPageFromUrl()` gains a `tid` parameter: `book.html?page=X&tid=ID` scrolls to `[data-tid="ID"]` and highlights it. The existing `q=` behaviour is unchanged.

#### UX Behavior
When a user hovers over (180ms debounce), clicks, or focuses + presses `Enter`/`Space` on any `.a-ref` span in `book.html` / `book_en.html`:

1. **Tag Data Loading via a Provider**:
   - `assets/ayah-popover.js` asks an optional page-supplied provider for tags: `POPOVER_TEXT.getAyahTags(surah, ayah) -> Promise<{topics, current?} | null>`. With no provider, the popover behaves exactly as today.
   - **Book pages** supply a provider that lazily fetches `data/quran_ayah_statistics.json` (after `POPOVER_TEXT.preloadDelay`, following `quran_text_hafs.json`) and caches it in memory.
   - **Explorer pages** (`index*.html`) supply a provider built from the `data/quran_topics.json` that `assets/explorer.js` has already loaded. This avoids a second download, and the topic IDs are the same (see **Topic ID Contract**). The label rules from §2 live in one small shared module, `assets/topic-labels.js`, so the exporter's Python output and this client-side copy are checked against each other by a test.
2. **Stale-Response Guard**:
   - `showAyahPopover` is `async`. After **every** `await` (Ayah text and tags), it returns early if `activeRef !== el`, so a slow response cannot overwrite the popover after the reader has moved to another reference. This also fixes the existing race on the text load.
3. **Popover Layout (Enhanced `#ayahPopover`)**:
   - **Header**: Surah name & Ayah number(s) + Close button (unchanged).
   - **Ayah Text Section**: Canonical RasmUthmani text (unchanged).
   - **Related Topic Tags Section** (new `.popover-tags-section`):
     - Header label: e.g. `🏷️ المواضيع المرتبطة (23)` / `🏷️ Related Topics (23)`.
     - **Current Topic Highlighting**: Reads `data-tid` from the closest preceding topic heading of the hovered `.a-ref` in the book DOM, and marks the chip with that ID as `.popover-tag-current`. No title matching is involved.
     - **Tag Chips**:
       - Each chip shows `display_title`, or `label` when the title is ambiguous among this Ayah's tags, plus a `title` tooltip with the full hierarchy (`أركان الإسلام › رابعاً: الصلاة › الحض عليها — ص ١٥`).
       - Clicking a chip in `book.html` / `book_en.html` navigates **in place, without a reload**: it jumps to the target page, scrolls to and highlights `[data-tid="ID"]`, updates the URL with `history.replaceState` (`?page=X&tid=ID#page-X`), then closes the popover. A full `book.html?…` navigation would reload a page with about 12.7k references and, with `q=title`, could land on the wrong one of two same-titled topics on a page.
       - On explorer pages, a chip links to `book.html?page=X&tid=ID#page-X`.
     - **Overflow Handling**:
       - Displays up to **8 tags** initially; if an Ayah has more (e.g., `2:177` with 23 tags), displays a compact `+15 أخرى` / `+15 more` button that expands all tags inline inside the scrollable popover body.
     - **Range Citations (`from < to`)**:
       - For multi-Ayah ranges (e.g. `2:177-180`), attaches each Ayah's compact tag strip directly beneath its `.popover-ayah-item` (capped at 4 chips + expandable `+N`), keeping the relationship between each Ayah and its exact tags unambiguous.
4. **Sizing & Positioning**:
   - Currently `ayah-popover.js` only hides on outside click or `Escape`, so moving the cursor into `#ayahPopover` already keeps it open; keep it that way.
   - Raise popover `max-width` to `420px` and add `max-height: 380px` with vertical scrolling. The horizontal clamp in `showAyahPopover` currently hard-codes `390` / `410`; replace it with the measured `popover.offsetWidth`.
   - **New behaviour:** flip the popover above the reference when it would overflow the bottom of the viewport. Today it is always placed below.
5. **Shared Optional Config Flag**:
   - Tags appear only when the page supplies `POPOVER_TEXT.getAyahTags` (`book*.html` and `index*.html`).

---

## 6. Navigation, SEO & Repository Integration

| File | Update |
| :--- | :--- |
| `index.html`, `book.html`, `report.html` | Add `إحصائيات الآيات` (`stats.html`) link to `.nav-center-menu` and verify 375px mobile layout stays on screen. |
| `index_en.html`, `book_en.html`, `report_en.html` | Add `Ayah Stats` (`stats_en.html`) link to `.nav-center-menu`. |
| `404.html` | No change (it has no `.nav-center-menu`). |
| `index.html`, `index_en.html` | Add `data/quran_ayah_statistics.json` card to the "Data & Documentation" download section. |
| `sitemap.xml` | Add `stats.html`, `stats_en.html`, and `data/quran_ayah_statistics.json` with `hreflang` alternates. |
| `README.md`, `README_AR.md`, `README_EN.md` | Document the new Ayah Statistics JSON dataset, `stats.html` / `stats_en.html` dashboard, and Book-View hover topic tags. |

---

## 7. Phased Implementation Plan

### Phase 1 — Statistics Engine & JSON Export
- [x] Create `export_ayah_statistics.py` to generate `data/quran_ayah_statistics.json` (label rules from §2, topic ID contract, dedup rule).
- [x] Add the deduplicating `v_ayah_topic_stats` view and export hook to `build_db.py`.
- [x] Add `get_top_tagged_ayahs()` and `get_ayah_tag_summary()` to `src/db.py`; reuse `get_topics_by_ayah()`.
- [x] Run `python build_db.py` / `python export_ayah_statistics.py` and verify output counts match `data/quran_topics.db` exactly.

### Phase 2 — Book View Hover Topic Tags
- [x] Add `data-tid` to topic headings in `export_book_data.py`, regenerate `book.html` / `book_en.html`, and report unmatched headings.
- [x] Add `tid` deep-link support to `assets/book.js` `initPageFromUrl()`, plus an in-place "go to topic" helper used by the popover chips.
- [x] Enhance `assets/ayah-popover.js`: tag provider hook, stale-response guard, tag chips (single + range, current-topic highlighting via `data-tid`, `+N more` expand, in-place navigation), measured-width clamping and flip-above.
- [x] Add `assets/topic-labels.js` and the explorer tag provider (built from `explorer.js`'s loaded `quran_topics.json`) for `index.html` / `index_en.html`.
- [x] Add popover tag styles & `POPOVER_TEXT` provider/strings to `book.html`, `book_en.html`, `index.html`, `index_en.html`.
- [x] Verify `export_book_data.py` still reproduces `book.html` / `book_en.html` cleanly (`tests/test_book_generator.py`).

### Phase 3 — Ayah Statistics HTML Dashboard
- [x] Create `assets/stats.js` implementing KPI hydration, interactive distribution chart, top-Ayahs leaderboard, search/filter/sort controls, paginated all-Ayahs explorer, Surah coverage table, and deep-link query parameter support (`?ayah=2:177`, `?surah=2`, `?tags=10`).
- [x] Create `stats.html` (Arabic RTL) and `stats_en.html` (English LTR) with consistent design system, SEO tags, accessible controls, and `#ayahPopover` integration.
- [x] Add the popover footer link `عرض في الإحصائيات ←` / `View in Stats →` (`stats.html?ayah=2:177` / `stats_en.html?ayah=2:177`) now that the stats pages exist.

### Phase 4 — Site Navigation, SEO & Docs
- [x] Update top navigation bars across `index*.html`, `book*.html`, `report*.html`.
- [x] Update `sitemap.xml`, `README.md`, `README_AR.md`, and `README_EN.md`.

### Phase 5 — Testing & Quality Gates
- [x] Create `tests/test_ayah_statistics.py`:
  - Validates JSON schema, Kufic total (6,236), tagged + untagged = 6,236, total mappings = 18,521, `total_unique_topics_citing_ayahs` = 1,126, top Ayah (`2:177` = 23 tags), distribution covers `0..max` and sums to 6,236, Surah stats count = 114, and per-Ayah consistency with SQLite `v_ayah_topic_stats`.
  - Asserts `s + r == len(t)` for every Ayah and that `topic_ayahs` has no duplicate `(topic_id, surah, ayah)` triples (so a future data change that introduces them is noticed).
  - Asserts the **Topic ID Contract**: id → title agrees across `topics` in SQLite, the stats JSON and `quran_topics.json`.
  - Asserts every `label` is unique and contains no empty context (`"› "` prefix) or doubled segment.
  - Asserts `assets/topic-labels.js` produces the same labels as the exporter (run through Node, skipped when Node is not installed, like `test_inline_scripts_parse`).
- [x] Extend `tests/test_book_generator.py`: every citing topic has exactly one `data-tid` heading in each book page.
- [x] Extend `tests/test_site_smoke.py`:
  - Add `stats.html` and `stats_en.html` to `PAGES` and mobile nav tests.
  - Test that `stats.html` / `stats_en.html` render KPI cards, top Ayahs (`2:177`), distribution bars, search filtering, and Surah table without JS or HTTP errors.
  - Test that hovering/clicking an `.a-ref` in `book.html` / `book_en.html` renders `.popover-tag-chip` elements inside `#ayahPopover`, marks the enclosing topic as `.popover-tag-current`, and that clicking a chip highlights the right `[data-tid]` heading without a page reload.
  - Test that quickly moving between two references leaves the popover showing the second one (stale-response guard).
  - Test that `index.html` shows tag chips without requesting `data/quran_ayah_statistics.json`.
- [x] Run full verification suite:
  - `python scripts/check_inline_js.py`
  - `pytest tests/`
  - Marqoom terminology audit on all new and modified files (`pre-commit` not installed in this environment).

---

## 8. Design Decisions

1. **Bilingual Pages:** Create both Arabic (`stats.html`) and English (`stats_en.html`) dashboards to match `index`/`book`/`report`. *(Recommended: Yes)*
2. **Hover Tags Scope:** Show related topic tags in `#ayahPopover` on **both** Book View (`book*.html`) and Interactive Explorer (`index*.html`). The book uses `data/quran_ayah_statistics.json`; the explorer builds tags from the `data/quran_topics.json` it already loads, through the `getAyahTags` provider. *(Recommended: Yes, as described)*
3. **Range Citations in Tag Counts:** Count both direct single-Ayah citations and range-expanded citations in each Ayah's tag total (matching `topic_ayahs` in SQLite), while also offering a sort for "Direct single citations" on `stats.html`. *(Recommended: Yes)*
