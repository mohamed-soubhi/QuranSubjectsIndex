# Improvement Plan: Review Follow-up, Book 2 Integration & Mobile

> **Project:** QuranSubjectsIndex (`فهرس مواضيع القرآن الكريم` + `معجم مواضيع القرآن الكريم`)
> **Baseline:** `main` at `e4ea634` (4 Dec 2026): Book 1 site v2.0, Book 2 pages, multi-book SQLite, combined statistics
> **Inputs:** the project review (20 findings + 4 phone mockups) and the owner's comments on each point
> **Status:** Approved 4 Dec 2026. Phases 0 and 1 are done (PR #1). Current state and next steps: [`HANDOFF.md`](HANDOFF.md).

---

## 1. Decisions Already Made

| # | Topic | Decision |
| :-- | :-- | :-- |
| 1 | Deploy | The repository stays public (open source, no secrets). Build a minimal `_site/` so deploys are fast. |
| 2 | Rights | Add a note to each book: the authors could not be reached, and we welcome contact and feedback. Credit each book's author by name. |
| 3 | CI tests | Run the test suite in GitHub Actions before every deploy (free for public repos). |
| 4 | Book view on phones | Show one column on phones. The JSON and DB keep the printed two-column layout. |
| 5 | Popover on phones | Bottom sheet. Build it **on a branch first** and show screenshots and a recording before merging (option A). |
| 6–20 | Remaining review findings | Accepted as written. |
| Dev tab | Navigation | Add a **«للمطورين / Developers»** section for the verification reports, the DB/JSON downloads and the dataset docs. **The statistics stay in the main menu** (agreed). |
| Clean-up | Repository | Remove dummy, unused and obsolete files (list approved first), and document the extract → verify → build steps. |
| Book 2 | Scope | Every phase covers Book 2's pages, statistics and DB tables, not only Book 1. |

---

## 2. Current State (`e4ea634`)

### Pages

| Page | Book | Languages | Linked from | In sitemap |
| :-- | :-- | :-- | :-- | :-- |
| `index.html` (landing + explorer) | Book 1 only | AR, EN | nav | ✅ |
| `book.html` | Book 1 | AR, EN | nav | ✅ |
| `stats.html` (3-tab switcher) | Book 1 | AR, EN | nav | ✅ |
| `report.html` | Book 1 | AR, EN | nav | ✅ |
| `combined_stats.html` | Book 1 + 2 | AR only | stats tabs | ❌ |
| `mujam_mawadi_alquran/mujam_book.html` | Book 2 | AR only | Book 2 stats | ❌ |
| `mujam_mawadi_alquran/mujam_stats.html` | Book 2 | AR only | stats tabs | ❌ |
| `mujam_mawadi_alquran/ERRATA_REPORT.html`, `COMPARISON_AUDIT_REPORT.html` | Book 2 | AR | Book 2 pages | ❌ |

### Data

| Item | Size | Notes |
| :-- | --: | :-- |
| `data/quran_topics.db` (LFS) | — | Multi-book: `books`, `book_id` on all topic tables, `errata`, `extraction_fixes` |
| Book 1: 1,292 topics · 18,521 Ayah links · 5,534 Ayahs | | `data/quran_topics.json`, `data/quran_ayah_statistics.json` |
| Book 2: 868 topics · 17,676 Ayah links · 6,187 Ayahs | | `mujam_mawadi_alquran/mujam_curated.json` (2.0 MB), `mujam_ayah_statistics.json` (0.7 MB) |
| Combined: **6,230 of 6,236 Ayahs covered** | | `data/combined_ayah_statistics.json` (1.6 MB) |
| Book 2 author / reviewer | | محمد فايز كامل / د. علي أبو الخير (from the `books` table) |

### Problems this plan addresses
- Book 2 and the combined statistics are invisible from the landing page, the explorer, the sitemap and the README.
- Book 2's public pages and data sit inside its extraction workspace (`AGY-extract/`, `CLAUDE-extract/`, Phase A files, two PDFs including a 140 MB scan).
- The deploy uploads the whole repository, and tests never run in CI.
- The review's mobile, performance and clean-up findings (now also apply to the Book 2 pages, which use the same two-column layout).
- Housekeeping: 13 files show as modified with **line-ending changes only** (`git diff --ignore-cr-at-eol` is empty). Decide whether to discard or normalize them before Phase 1 (see §6).

---

## 3. Target Site Structure

### Navigation (both languages)

```
المستعرض | الكتب ▾                 | الإحصائيات ▾          | للمطورين | حول المشروع
           ├ فهرس مواضيع القرآن      ├ الكتاب الأول
           └ معجم مواضيع القرآن      ├ الكتاب الثاني
                                     └ الإحصائيات المجمّعة
```

On phones these become the existing hamburger menu with two expandable groups.

### URLs and folders

Book 2's pages have never been in the sitemap or linked from the landing page, so they can move now without breaking public links.

```
/index.html, /index_en.html            landing + explorer (both books)
/fahras_book.html, /fahras_book_en.html Book 1 reader           (renamed from book*.html; redirect stubs kept at book*.html)
/mujam_book.html, /mujam_book_en.html  Book 2 reader            (from mujam_mawadi_alquran/mujam_book.html; _en in Phase 2b)
/stats.html, /stats_en.html            Book 1 statistics        (unchanged)
/mujam_stats.html, /mujam_stats_en.html       Book 2 statistics   (moved; _en in Phase 2b)
/combined_stats.html, /combined_stats_en.html combined statistics (_en in Phase 2b)
/developers.html, /developers_en.html  NEW (Phase 3): reports, downloads, dataset docs
/report.html, /report_en.html          Book 1 verification report (linked from Developers)
/reports/mujam_errata.html             Book 2 errata            (moved)
/reports/mujam_audit.html              Book 2 comparison audit  (moved)
/data/…                                all public JSON + DB + MD, including mujam_curated.json, mujam_curated.md, and mujam_ayah_statistics.json
/mujam_mawadi_alquran/                 Book 2 WORKSPACE only (extraction, review, PDFs)
```

Generators (`export_mujam_book.py`, `export_mujam_statistics.py`, `build_db.py`, `export_combined_statistics.py`) write to the new paths, and the `books.html_page` / `json_path` columns are updated to match.

---

## 4. Phases

Each phase is one branch and one pull request. All tests must pass, and every page is checked at 390 px and 1280 px before merge.

### Phase 0 — Line endings (15 min)
- [x] Added `* text=auto` to `.gitattributes` and renormalized. Only two Book 2 files were stored with CRLF; the 13 "modified" files were clean afterwards.

### Phase 1 — Fast deploy and CI (#1, #3, #16)
- [x] `scripts/build_site.py`: copy an **explicit list** of public files (pages, `assets/`, `data/`, favicon, manifest, sitemap, robots, reports) into `_site/`, and stamp one version (the commit hash) on every `assets/*.js|css` and data URL.
- [x] Book 1's PDF (15 MB) and Book 2's 6 MB PDF stay downloadable. Book 2's 140 MB scan (`muallim-tajwid.pdf`) is linked from GitHub instead of being copied to Pages.
- [x] `.github/workflows/pages.yml`: a `test` job (Python, `pip install`, Playwright Chromium, `pytest`, `pre-commit run --all-files`); `deploy` gets `needs: test` and uploads `_site/`. Both jobs pull every LFS file except the 140 MB scan (`git lfs pull --exclude=mujam_mawadi_alquran/muallim-tajwid.pdf`).
- [x] `tests/test_build_site.py`: every sitemap URL is in `_site/`, no workspace files, under 100 MB, asset URLs versioned, scan linked to GitHub, broken links fail the build.
- **Done when:** a push runs tests and then deploys in a few minutes, and the deployed size drops from about 350 MB to under 100 MB (**94.4 MB**, 51 files).

### Phase 2 — Book 2 and combined statistics in the main site
- [x] Move Book 2's public pages and data to root/`data/`/`reports/` (`mujam_book.html`, `mujam_stats.html`, `reports/mujam_errata.html`, `reports/mujam_audit.html`, `data/mujam_curated.json`, `data/mujam_curated.md`, `data/mujam_ayah_statistics.json`), rename Book 1 to symmetric `fahras_book.html` / `fahras_book_en.html` (keeping redirect stubs at `book.html` / `book_en.html`), and update generators, `books` table, cross-links, `scripts/build_site.py`, and tests.
- [x] **Landing page:** two-book showcase cards + combined headline **6,230 of 6,236 Ayahs indexed across both books (99.90%)**.
- [x] **Explorer:** searches **all books by default** (`assets/explorer.js`) with book filter chips (الكل / الفهرس / المعجم) + dynamic per-book counts, Book 2 deferred right after first paint, and colored book badges on result cards.
- [x] **Popover tags:** book flag badges (`الفهرس` / `المعجم`) on popover tag chips in the Explorer & combined view.
- [x] **Credits and contact notes (#2):** added on each book's reader, statistics pages, landing pages, and both READMEs + `LICENSE` (MIT code / CC BY 4.0 data).
- [x] `sitemap.xml` updated with all new URLs; `robots.txt` simplified (#19).
- [x] `README.md` / `README_EN.md` updated to unified multi-book editions; duplicate `README_AR.md` removed (#13).
- [x] **English (this phase):** English landing page, explorer, nav, and README present Book 2 & Combined Statistics with "Arabic only for now" notes; full English pages come in Phase 2b.
- **Done when:** both books and the combined statistics are reachable from the landing page and menu in two taps, and the explorer searches both books.

### Phase 2b — English pages for Book 2 and the combined statistics
Same rule as Book 1's English pages: **the interface is English; the printed index text stays in Arabic** (topic titles, headings, Ayah text). Surah names, numbers, counts and explanations are in English.
- [x] `mujam_book_en.html`: generated by `export_mujam_book.py` from the same data as `mujam_book.html` (the way `export_book_data.py` builds `fahras_book_en.html`), with an English toolbar, notes, credits and the contact note.
- [x] `mujam_stats_en.html` and `combined_stats_en.html`: English `STATS_TEXT` / UI strings reusing the shared `assets/stats.js` and `assets/ayah-popover.js`.
- [ ] **Heading glosses (optional, owner-reviewed):** short English glosses beside the Arabic for Book 2's 14 chapter (باب) headings and Book 1's 15 Major Topics, e.g. «أركان الإسلام — Pillars of Islam». They are stored in one reviewed file (`data/heading_glosses_en.json`) and shown as secondary text, never as a replacement for the printed title.
- [x] Popover on the English pages: English Surah names and labels, and Arabic tag chips with the book flag.
- [x] `hreflang` pairs, canonical links, sitemap entries and the language switch on all three pages; remove the "Arabic only for now" labels from Phase 2.
- [x] Add the three pages to the smoke tests (`PAGES`, the mobile nav test, the one-`h1` and labelled-controls test).
- [x] Marqoom terminology check on all English strings.
- **Done when:** every Arabic page has an English counterpart, and the language switch on each page leads to its own counterpart.

### Phase 3 — Shared styles and the Developers page (#7)
- [x] `assets/site.css`: colour tokens, nav, buttons, cards, popover. Remove the duplicated inline copies from all pages, including the Book 2 pages and `combined_stats.html`. Fixes the drifted report header.
- [x] `developers.html` / `developers_en.html`: the dataset docs (files, schema, `book_id`), downloads for both books (DB, JSON), the verification reports for both books, the untagged-Ayahs verification report, and how to rebuild.
- [x] Move the JSON/DB/report buttons out of the book toolbars into Developers.

### Phase 4 — Mobile (#4, #5, #6, #8–#12, #15), for all reader and statistics pages
- [x] **Bottom-sheet popover (#5, #12): built first on its own branch.** Phone screenshots and a short recording captured and approved by owner (PR #5).
- [x] **Book readers (`fahras_book*.html`, `mujam_book*.html`):** one column under 600 px; a 48 px page bar on top (`102 px` total pinned chrome `<= 110 px`) and a fixed bottom bar (Pages, Search, Explorer, More); `>= 32 px` padded Ayah touch targets; tap wording instead of mouse wording.
- [x] `content-visibility: auto` on every printed page section; single-page mode by default on phones (#9).
- [x] **Statistics pages (Book 1, Book 2, combined):** horizontal distribution bars under 600 px, a 2 × 2 KPI grid, one collapsible "Filter" drawer toggle, text no smaller than 12 px (#10, #11).
- [x] **Data loading (#8):** on touch devices and with Save-Data, defer Quran text and statistics preloading until first tap.
- **Done when:** at 390 × 844 no page pins more than about 110 px at the top, no popover runs off screen, and all tap targets on Ayah numbers are at least 32 px.

### Phase 5 — Polish (#17, #18)
- [x] Self-hosted `woff2` subsets of Amiri (Arabic/Latin 400, 700, 400 italic), Cairo (Arabic/Latin variable 400–900), and Inter (Latin variable 400–900) in `assets/fonts/` (`480.9 KB` total, OFL-1.1), declared in `assets/site.css` with all external Google Fonts links removed.
- [x] Dark mode on the shared tokens (`assets/site.css` + zero-FOUC `assets/theme.js` with navbar toggle, `localStorage` persistence, and live `prefers-color-scheme` tracking), keeping the printed book pages warm low-glare cream paper on a dark reading desk.

### Phase 6 — Clean-up and pipeline documentation (#13, #14, #20)
- [ ] **Inventory first:** a table of every file proposed for deletion or moving (for example `chunk1.jpg`, `quran_topics_index.md`, `COMPARISON_REPORT.md`, `__pycache__/`, the extraction scripts, old screenshots), with a reason for each. **Nothing is deleted until the list is approved.**
- [ ] Move the extraction tools to `tools/` (Book 1) and keep Book 2's in its workspace. Move reports to `docs/`.
- [ ] `docs/PIPELINE.md`: for each book, **extract** (models, prompts, page slicing) → **verify** (multi-model comparison, Phase A review, errata) → **curate** → **build** (DB, JSON, statistics, HTML) → **publish** (`build_site.py`, CI), with the exact commands.
- [ ] A Claude Code skill, `.claude/skills/add-index-book/SKILL.md`, that walks through adding a third book with the same steps and checks.
- [ ] Split `requirements-dev.txt` and pin CI versions (#20).

### Phase 7 — The Combined Index (الفهرس المجمع), future feature
A new index built from both books: topics found in both are merged, conflicts are reviewed and resolved, and the result is published as a new JSON (`data/combined_index.json`), a new DB (`data/combined_index.db`) and new pages (`combined_index.html`, then `_en`). The source books are never edited. **Full plan: [`COMBINED_INDEX_PLAN.md`](COMBINED_INDEX_PLAN.md).**
- [ ] 7a: matching and a candidates report. A first measurement: 392 shared titles, 310 Book 2 topics sharing ≥ 50% of their Ayahs with a Book 1 topic, and 78 same-title conflict candidates.
- [ ] 7b: review loop; every merge, split and title choice is recorded in `data/combined_index_decisions.json`.
- [ ] 7c: build the JSON and DB, with tests (every source topic accounted for, Ayah union, coverage 6,230 of 6,236).
- [ ] 7d: Arabic page and site integration (landing card, menu, an «المجمع» explorer filter).
- [ ] 7e: English page.
- Starts after Phases 3–4. Owner questions are in §10 of that plan.

---

## 5. Findings → Phases

| Finding | Phase | Finding | Phase |
| :-- | :-- | :-- | :-- |
| #1 Deploy only site files | 1 | #11 KPI cards | 4 |
| #2 Rights note and credits | 2 | #12 Popover focus | 4 |
| #3 Tests in CI | 1 | #13 Duplicate README | 2 |
| #4 Book toolbar on phones | 4 | #14 Root clean-up | 6 |
| #5 Bottom-sheet popover | 4 (branch first) | #15 Tap wording | 4 |
| #6 Tap targets | 4 | #16 Asset versions | 1 |
| #7 Shared styles | 3 | #17 Fonts | 5 |
| #8 Lazy data loading | 4 | #18 Dark mode | 5 |
| #9 `content-visibility` | 4 | #19 `robots.txt` | 2 |
| #10 Stats chart on phones | 4 | #20 Requirements | 6 |

---

## 6. Answered Questions (4 Dec 2026)

1. **Line endings:** normalize the repository with `.gitattributes`, in one separate commit. ✅
2. **Book 2 scan (`muallim-tajwid.pdf`, 140 MB):** link it from GitHub; do not deploy it to Pages. ✅
3. **English:** launch Book 2 and the combined statistics in Arabic first (Phase 2), then build the English pages (Phase 2b). ✅
4. **Explorer default:** all books, with a book flag on each result. ✅

---

## 7. Quality Gates (every phase)
- `pytest` (all tests, including `test_mujam_curated.py` and the multi-book `test_db.py`)
- `pre-commit run --all-files` (Marqoom `quranic-data` and `quranic-terminology`, `check-inline-js`)
- Phone-size check of every changed page at 390 × 844: no horizontal scroll, no console errors, popover on screen
- Data counts unchanged unless the phase is meant to change them: Book 1 18,521 links, Book 2 17,676, combined 6,230 Ayahs
