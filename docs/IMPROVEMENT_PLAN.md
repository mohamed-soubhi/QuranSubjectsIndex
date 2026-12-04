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
/book.html, /book_en.html              Book 1 reader            (unchanged)
/mujam.html, /mujam_en.html            Book 2 reader            (from mujam_mawadi_alquran/mujam_book.html; _en in Phase 2b)
/stats.html, /stats_en.html            Book 1 statistics        (unchanged)
/mujam_stats.html, /mujam_stats_en.html       Book 2 statistics   (moved; _en in Phase 2b)
/combined_stats.html, /combined_stats_en.html combined statistics (_en in Phase 2b)
/developers.html, /developers_en.html  NEW: reports, downloads, dataset docs
/report.html, /report_en.html          Book 1 verification report (linked from Developers)
/reports/mujam_errata.html             Book 2 errata            (moved)
/reports/mujam_audit.html              Book 2 comparison audit  (moved)
/data/…                                all public JSON + DB, including mujam_curated.json and mujam_ayah_statistics.json
/mujam_mawadi_alquran/                 Book 2 WORKSPACE only (extraction, review, PDFs); never deployed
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
- [ ] Move Book 2's public pages and data to the paths in §3, and update the generators, the `books` table, the cross-links and the tests.
- [ ] **Landing page:** replace the single-book hero with a "two books" section: one card per book (title, author, topics, Ayahs covered, «اقرأ الكتاب» and «الإحصائيات») and a combined headline: **6,230 of 6,236 Ayahs are indexed across both books**.
- [ ] **Explorer:** searches **all books by default**, with a book filter (الكل / الفهرس / المعجم). Book 1 data loads first as today; Book 2 data (`mujam_curated.json`, about 2 MB raw) loads right after first paint. Each result card carries a **book flag** (a coloured badge: «الفهرس» / «المعجم»), and the filter chips show the result count per book.
- [ ] **Popover tags:** on the combined page and in the "All" explorer view, mark each tag chip with its book.
- [ ] **Credits and contact notes (#2):** on each book's reader, its statistics page and both READMEs: the author's name, the source edition, a note that the authors could not be reached, and an invitation to get in touch through GitHub Issues. Add a `LICENSE` file (code) and state the data licence beside it.
- [ ] `sitemap.xml`: add `mujam.html`, `mujam_stats.html`, `combined_stats.html`, `developers*.html` and the Book 2 data files. Simplify `robots.txt` (#19).
- [ ] `README.md` / `README_EN.md`: present both books, the multi-book DB schema (`books`, `book_id`) and the combined statistics. Remove `README_AR.md` (identical to `README.md`, #13).
- [ ] **English (this phase):** the English landing page, explorer, menu and README present Book 2 and the combined statistics, with an "Arabic only for now" label on links to those pages. The English pages themselves come in Phase 2b.
- **Done when:** both books and the combined statistics are reachable from the landing page and menu in two taps, and the explorer searches both books.

### Phase 2b — English pages for Book 2 and the combined statistics
Same rule as Book 1's English pages: **the interface is English; the printed index text stays in Arabic** (topic titles, headings, Ayah text). Surah names, numbers, counts and explanations are in English.
- [ ] `mujam_en.html`: generated by `export_mujam_book.py` from the same data as `mujam.html` (the way `export_book_data.py` builds `book_en.html`), with an English toolbar, notes, credits and the contact note.
- [ ] `mujam_stats_en.html` and `combined_stats_en.html`: English `STATS_TEXT` strings for the shared `assets/stats.js`. No new chart code.
- [ ] **Heading glosses (optional, owner-reviewed):** short English glosses beside the Arabic for Book 2's 14 chapter (باب) headings and Book 1's 15 Major Topics, e.g. «أركان الإسلام — Pillars of Islam». They are stored in one reviewed file (`data/heading_glosses_en.json`) and shown as secondary text, never as a replacement for the printed title.
- [ ] Popover on the English pages: English Surah names and labels, and Arabic tag chips with the book flag.
- [ ] `hreflang` pairs, canonical links, sitemap entries and the language switch on all three pages; remove the "Arabic only for now" labels from Phase 2.
- [ ] Add the three pages to the smoke tests (`PAGES`, the mobile nav test, the one-`h1` and labelled-controls test).
- [ ] Marqoom terminology check on all English strings.
- **Done when:** every Arabic page has an English counterpart, and the language switch on each page leads to its own counterpart.

### Phase 3 — Shared styles and the Developers page (#7)
- [ ] `assets/site.css`: colour tokens, nav, buttons, cards, popover. Remove the duplicated inline copies from all pages, including the Book 2 pages and `combined_stats.html`. Fixes the drifted report header.
- [ ] `developers.html` / `developers_en.html`: the dataset docs (files, schema, `book_id`), downloads for both books (DB, JSON), the verification reports for both books, the untagged-Ayahs verification report, and how to rebuild.
- [ ] Move the JSON/DB/report buttons out of the book toolbars into Developers.

### Phase 4 — Mobile (#4, #5, #6, #8–#12, #15), for all reader and statistics pages
- [ ] **Bottom-sheet popover (#5, #12): built first on its own branch.** I send phone screenshots and a short recording before it is merged.
- [ ] **Book readers (`book*.html`, `mujam.html`):** one column under 600 px; a 48 px page bar on top and a bottom bar (Pages, Search, Explorer, More); padded Ayah numbers on touch screens; tap wording instead of mouse wording.
- [ ] `content-visibility: auto` on every printed page section; single-page mode by default on phones (#9).
- [ ] **Statistics pages (Book 1, Book 2, combined):** horizontal distribution bars under 600 px, a 2 × 2 KPI grid, one "Filter" sheet, text no smaller than 12 px (#10, #11).
- [ ] **Data loading (#8):** on touch devices and with Save-Data, load the Quran text and statistics on first tap; consider per-Surah text files.
- **Done when:** at 390 × 844 no page pins more than about 110 px at the top, no popover runs off screen, and all tap targets on Ayah numbers are at least 32 px.

### Phase 5 — Polish (#17, #18)
- [ ] Self-hosted `woff2` subsets of Amiri, Cairo and Inter.
- [ ] Dark mode on the shared tokens, keeping the cream printed page recognisable.

### Phase 6 — Clean-up and pipeline documentation (#13, #14, #20)
- [ ] **Inventory first:** a table of every file proposed for deletion or moving (for example `chunk1.jpg`, `quran_topics_index.md`, `COMPARISON_REPORT.md`, `__pycache__/`, the extraction scripts, old screenshots), with a reason for each. **Nothing is deleted until the list is approved.**
- [ ] Move the extraction tools to `tools/` (Book 1) and keep Book 2's in its workspace. Move reports to `docs/`.
- [ ] `docs/PIPELINE.md`: for each book, **extract** (models, prompts, page slicing) → **verify** (multi-model comparison, Phase A review, errata) → **curate** → **build** (DB, JSON, statistics, HTML) → **publish** (`build_site.py`, CI), with the exact commands.
- [ ] A Claude Code skill, `.claude/skills/add-index-book/SKILL.md`, that walks through adding a third book with the same steps and checks.
- [ ] Split `requirements-dev.txt` and pin CI versions (#20).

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
