# Plan: The Combined Index (الفهرس المجمع)

> **Status:** Future feature, planned 4 Dec 2026, not started. It is Phase 7 of [`IMPROVEMENT_PLAN.md`](IMPROVEMENT_PLAN.md) and starts after Phases 3–4, so its pages reuse the shared styles and the mobile popover.
> **Goal:** one new index built from both books. Topics that appear in both books are merged into one topic, conflicts between the books are reviewed and resolved, and the result is published as a new **JSON**, a new **DB** and new **HTML** pages.

---

## 1. What It Is, and What It Is Not

- **It is** a new, derived index. Each unified topic lists every Ayah that either book cites for it, and shows which book cites each Ayah, with links to the printed page in each book.
- **It is not** an edit of either book. `fahras_book` (Book 1) and `mujam_book` (Book 2) stay exactly as printed. Their JSON, their DB rows and their readers do not change.
- **It is not** the combined statistics page. That page counts Ayah coverage across the books; the combined index merges the **topics** themselves.
- Every merge, split and title choice is a **recorded decision** that a person reviewed. A rebuild never re-decides on its own.

## 2. Why It Is Worth Doing: Measured Overlap

A first pass on `main` (titles normalized by removing diacritics, tatweel, the numbering prefix such as «٣ ـ» and the article ال; Ayah sets compared with the Jaccard index) gives:

| Measure | Result |
| :-- | :-- |
| Topics | Book 1: 1,292 (1,126 cite Ayahs) · Book 2: 868 (744 cite Ayahs) |
| Book 2 titles that exactly match a Book 1 title | 404 (392 distinct titles) |
| Book 2 topics with 3+ Ayahs whose best Book 1 match shares ≥ 50% of Ayahs | 310 of 424 |
| … shares 30–50% / 10–30% / under 10% | 59 / 45 / 10 |
| Same-title pairs whose Ayahs agree (Jaccard ≥ 0.8) | 237 |
| Same-title pairs whose Ayahs mostly differ (Jaccard < 0.3) | **78 conflict candidates** |
| Titles repeated **inside** one book (under different parents) | Book 1: 52 · Book 2: 14 |

Examples:
- «١ ـ وجوده تعالى» (Book 2) matches «وجوده» (Book 1) with 64% shared Ayahs.
- «ب ـ له الأسماء الحسنى» matches «أسماء الله الحسنى» with 100% shared Ayahs, even though the titles differ.
- «٨ ـ ذو انتقام» matches «ذو انتقام» with 100% shared Ayahs.

**What this means:**
- Most of Book 2 overlaps Book 1, so merging is worthwhile.
- Titles alone are **not** enough. The same title can name different topics under different parents (52 and 14 repeats inside each book), and different titles can name the same topic. Matching must use the **title, the parent path and the Ayahs together**.

These numbers are estimates from a quick script. Stage 7a reproduces them properly and commits the method.

## 3. Principles

1. **Provenance on everything.** Each unified topic keeps a link to every source topic it came from: book, source topic id, printed title, page, column and parent path. Each Ayah keeps the list of books that cite it.
2. **Union, never drop.** A merged topic's Ayahs are the union of its sources. An Ayah cited by only one book is kept and marked with its book; it is **not** treated as an error.
3. **Printed forms are kept.** Ranges («٥-٧») and single citations stay as printed per source. Ayah sets are expanded only for comparing and counting.
4. **Errata follow the source.** Citations that a book's errata or validation marks invalid (for example Book 1's 77:78, or Book 2's `valid: false`) are not counted as Ayahs; they are shown with the existing errata note.
5. **Decisions are data.** Human decisions live in one reviewed file, `data/combined_index_decisions.json`, like Book 2's `phase_a_decisions.json`. The build is deterministic from the source books plus this file.
6. **Every source topic is accounted for.** It is merged, kept as its own unified topic, or excluded with a written reason. A test enforces this.
7. **Marqoom terminology** in all names, fields and English strings (`surah_number`, `ayah_number`, `RasmUthmani`, …).

## 4. Kinds of Match and Conflict

| Case | Example | Default handling |
| :-- | :-- | :-- |
| **Same topic, same title, Ayahs agree** | «ذو انتقام» in both, 100% | Auto-proposed merge; reviewer confirms in bulk |
| **Same topic, different titles** | «له الأسماء الحسنى» / «أسماء الله الحسنى» | Merge; one canonical title, the other kept as a searchable **alias** |
| **Same title, different topics (homonym)** | A title repeated under different parents | Keep separate; disambiguate the title with its parent, e.g. «X (في باب العبادات)» |
| **Same topic, Ayahs partly differ** | 30–80% overlap | Merge with the Ayah union; per-Ayah book marks show the difference; a note if the gap is large |
| **Same title, Ayahs mostly differ (true conflict)** | 78 candidates | **Manual review**: homonym (split) or same topic (merge with a conflict note) |
| **Level mismatch** | Book 1 subtopic ↔ Book 2 section | Place it at the level the unified tree needs; record both source levels |
| **One-to-many** | One Book 1 topic covers two Book 2 numbered items | Merge many-to-one, or keep the children under the merged parent |
| **Topic in one book only** | | Kept as is, with a single-book badge |

## 5. The Unified Tree (Hierarchy)

The books are organized differently:
- **Book 1:** 15 major topics → sections → subtopics.
- **Book 2:** 14 chapters (باب) → فصل → sections → lettered items → numbered items.

**Recommendation:** use **Book 1's 15 major topics as the backbone**, because they are fewer and broader.
- Each Book 2 chapter or section is mapped under one of them in a small reviewed mapping, `bab → major_topic`.
- A new top-level node is added only where nothing fits.
- The alternative, a new taxonomy, is more work and a bigger editorial claim. Owner decision, see §10.

## 6. Pipeline (Stages)

Code lives in `scripts/combined_index/`. Each stage is one branch and one pull request.

### 7a — Matching and the candidates report (no UI change)
- `match_topics.py` loads both books from `data/quran_topics.db` (`book_id`, `source_topic_id`, the parent path, the Ayah sets).
- Normalization reuses the explorer's rules (diacritics, alef forms, ة/ه, ى/ي) plus Book 2's numbering prefixes.
- For each candidate pair it scores the title similarity, the parent-path similarity and the Ayah Jaccard index, and sorts the pair into a §4 case.
- Output: `reports/combined_index_candidates.json` and a readable `reports/combined_index_candidates.html` with counts per case. Nothing is merged yet.
- **Done when:** the report reproduces §2 with a committed method, and the owner has looked at a sample from each case.

### 7b — Review loop and decisions
- A review page in the style of `PHASE_A_REVIEW_LOOP.html`:
  - each proposal shows both sources side by side (title, path, page link, Ayahs with the shared ones highlighted);
  - the reviewer chooses **merge / keep separate / edit title / move**, and can add a note;
  - bulk-confirm is allowed only for the high-confidence case.
- Optional pre-review by two models (as in the extraction work), so the person reviews the disagreements first. **The final decision is always a person's.**
- Decisions go to `data/combined_index_decisions.json`, with the schema checked by a test:
  - `{decision_id, action, source_topics: [{book_id, source_topic_id}], unified_title, aliases, parent, note, reviewed_by, reviewed_at}`.
- The `bab → major_topic` mapping is reviewed in this stage too.
- **Done when:** every candidate has a decision, and the 78 conflict candidates each have a written outcome.

### 7c — Build the JSON and the DB
- `build_combined_index.py` writes from the source data plus the decisions:
  - `data/combined_index.json`:
    - `metadata`: version, the source book versions, the decisions file hash and the counts;
    - `topics[]`: `{id, title, aliases, level, parent, path, sources: [{book_id, source_topic_id, printed_title, page, column}], references: [{surah_number, ayahs: [{ayah_number, books: ["book_1", "book_2"]}]}], notes}`.
  - `data/combined_index.db`, a new SQLite file:

    | Table | Content |
    | :-- | :-- |
    | `unified_topics` | `id, title, level, parent_id, path, note` |
    | `unified_topic_sources` | links to `(book_id, source_topic_id)` in `quran_topics.db`, with page and column |
    | `unified_topic_ayahs` | `unified_topic_id, surah_number, ayah_number, in_book_1, in_book_2` |
    | `unified_aliases` | alternative titles, searchable |
    | `merge_conflicts` | conflict cases and how each was resolved |
    | `decisions` | the reviewed decisions, for traceability |

    Plus FTS5 (trigram) on titles and aliases, as in the main DB.
- **Tests:**
  - every source topic is accounted for (§3.6);
  - each unified topic's Ayahs equal the union of its sources' Ayahs;
  - the Ayah coverage of the combined index equals the combined coverage, **6,230 of 6,236**;
  - Book 1 (18,521 links) and Book 2 (17,676 links) are unchanged;
  - the build is deterministic, so two builds give byte-identical output;
  - the Marqoom linters pass.
- Add both files to `scripts/build_site.py`, the Developers page downloads and `sitemap.xml`.

### 7d — HTML pages and site integration (Arabic)
- `combined_index.html` (الفهرس المجمع):
  - the unified tree, with search over titles and aliases;
  - each topic shows book badges («الفهرس» / «المعجم» / «كلاهما»), a link to the printed page in each book, and the Ayah list with a per-Ayah book mark;
  - the shared Ayah popover;
  - a note on topics with a resolved conflict.
- Credits on the page: both books, their authors, the note that the authors could not be reached with the GitHub Issues contact invitation, and a statement that this is a derived arrangement, not a printed work.
- Integration:
  - a third card on the landing page;
  - a menu entry under «الكتب» (or its own entry);
  - an «المجمع» option in the explorer's book filter;
  - links from each book's topic to its unified topic.
- Mobile from the start: one column and the bottom-sheet popover from Phase 4.

### 7e — English page
- `combined_index_en.html`, following the Phase 2b rule: the interface is in English and printed Arabic titles stay in Arabic, with the optional reviewed glosses.

## 7. Size and Performance
- Expected size: about 1,700–1,900 unified topics, so the JSON is likely 2–3 MB (the Ayah text is not embedded).
- The page loads the compact JSON and fetches the Quran text on demand, as the readers do. **Check:** the site stays under 100 MB (`test_build_site.py`).
- `combined_index.db` holds no Quran text. Join it with `quran_topics.db` (`ATTACH`) for the text. Owner decision, see §10.

## 8. Risks
- **Editorial judgment:** merging topics is interpretation. Keep it conservative (when unsure, keep separate), show the sources, and make every decision visible.
- **Review effort:** about 400 proposals plus 78 conflicts. Bulk-confirm the high-confidence group, and review the rest in batches by chapter.
- **Source changes:** if either book's data is corrected later, decisions that point to changed topics are flagged by the build (by the source topic hash) for re-review, never silently reused.

## 9. Order and Dependencies
- Starts after Phase 3 (shared styles) and Phase 4 (mobile popover). Stages 7a and 7b need no UI and can start earlier if wanted.
- It does not change any file that Phases 3–6 change, except `build_site.py`, `sitemap.xml`, the landing page, the menu and the explorer filter in 7c and 7d.

## 10. Questions for the Owner (before 7b)
1. **Tree backbone:** Book 1's 15 major topics (recommended), or a new taxonomy?
2. **Canonical title:** prefer Book 1's wording, Book 2's, or choose case by case? Recommended: the shorter, clearer title, with the other kept as an alias.
3. **Who reviews:** the owner alone, or also a scholar? Should the reviewer's name appear on the page?
4. **DB contents:** keep `combined_index.db` small without the Quran text (recommended), or make it self-contained with the `ayahs` table (about +25 MB)?
5. **English name:** "Combined Index", or "Unified Index" to avoid confusion with the "Combined Statistics" page?
