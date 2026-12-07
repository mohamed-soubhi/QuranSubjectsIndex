# Improvement Plan: Review Follow-up, Book 2 Integration & Mobile

> **Project:** QuranSubjectsIndex (`فهرس مواضيع القرآن الكريم` + `معجم مواضيع القرآن الكريم`)
> **Baseline:** `main` at `e4ea634` (4 Dec 2026): Book 1 site v2.0, Book 2 pages, multi-book SQLite, combined statistics
> **Inputs:** the project review (20 findings + 4 phone mockups) and the owner's comments on each point
> **Status:** Approved 4 Dec 2026. Phases 0–5 are done and live (v3.4.0, 5 Dec 2026). Phase 6 is waiting for the owner's approval of the clean-up list. **Review 2** (§8) fixes are in the Review 2 PR, and Phase 7 (the Combined Index) is planned. Current state: [`HANDOFF.md`](HANDOFF.md).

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

### Phase 6 — Clean-up and pipeline documentation (#13, #14, #20, R4, R5)
- [x] **Inventory approved & applied (R4):** removed 4 superseded static PNGs (`screenshots/01_home_page.png`–`04_book_first_page_with_tags.png`) + untracked local `chunk1.jpg` & `__pycache__/`; moved Book 1 extraction scripts (`run_pipeline.py`, `compare_extractions.py`, `build_golden_dataset.py`) to `tools/`; moved all 7 data/site build scripts (`build_db.py`, `export_*.py`, including Book 2's `export_mujam_book.py` & `export_mujam_statistics.py`) to `scripts/` (keeping `build_mujam_curated.py` in `mujam_mawadi_alquran/`); moved `COMPARISON_REPORT.md` → `reports/COMPARISON_REPORT.md`, `PROJECT_PRESENTATION.md` → `docs/PROJECT_PRESENTATION.md`, and `quran_topics_index.md` → `data/quran_topics_index.md`.
- [x] **Single-command rebuild & drift check (R5):** added `scripts/rebuild_all.py` (with `--check` mode verifying all 10 text/JSON/HTML outputs and `data/quran_topics.db` logical schema/rows/views) and wired it into CI.
- [x] `docs/PIPELINE.md`: complete end-to-end runbook (`extract → verify → curate → build → test → publish`) for Book 1, Book 2, and Combined data with exact commands.
- [x] `.claude/skills/add-index-book/SKILL.md`: step-by-step skill walking through adding Book 3+ with identical Marqoom, slim-DB, and Playwright checks.
- [x] Split pinned `requirements.txt` (runtime/build) and `requirements-dev.txt` (testing/Playwright/pre-commit) and updated CI (`#20`), preserving R6's per-attempt Pages artifact name.

### Phase 7 — The Combined Index (الفهرس المجمع), future feature
A new index built from both books: topics found in both are merged, conflicts are reviewed and resolved, and the result is published as a new JSON (`data/combined_index.json`), a new DB (`data/combined_index.db`) and new pages (`combined_index.html`, then `_en`). The source books are never edited. **Full plan: [`COMBINED_INDEX_PLAN.md`](COMBINED_INDEX_PLAN.md).** **Rules: [`COMBINE_METHODOLOGY.md`](COMBINE_METHODOLOGY.md) (منهجية الدمج), approved 7 Dec 2026.**
- [x] 7a: matching and a candidates report (`scripts/combined_index/match_topics.py` → `reports/combined_index_candidates.json` & `.html`, wired into `scripts/rebuild_all.py --check`). Reproducible measurement: 452 Book 2 exact-title matches (438 distinct), 311/423 Book 2 topics (≥3 Ayahs) sharing ≥50% of Ayahs with Book 1, 285 high-agreement auto-merge candidates, 115 partial-overlap candidates, 83 conflict candidates, 271 alias candidates, 127 one-to-many pairs, and a 14-row `bab → major_topic` mapping draft.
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

---

## 8. Review 2 — after Phases 0–5 (6 Dec 2026)

**Baseline:** `main` at `33710db` (v3.4.0, live). The plan's Phases 0–5 are merged and released. Phase 6 is waiting for the owner's approval of the clean-up inventory.

**How it was checked:**
- Full test suite: **218 passed**. `pre-commit run --all-files`: all three hooks pass.
- `scripts/build_site.py`: **65 files, 95.3 MB**.
- Data counts against the DB: Book 1 **18,521** links, Book 2 **17,676**, combined **6,230 / 6,236** Ayahs, all unchanged.
- The live site was opened in Playwright: 20 pages from the sitemap plus the redirect stubs, at 390 × 844 (light and dark) and at 1280 × 800.
- The last 6 runs on `main` and the generator code were read.

### 8.1 What is good now
- **The live site is clean:** no console errors, no failed requests and no horizontal scrolling on any page, in either theme or at either size. Every page has exactly one `h1`.
- **Phones meet the Phase 4 target:**
  - the pinned top bar is 54–64 px on every main page (the target was ≤ 110 px);
  - the book readers have a 57–59 px bottom bar;
  - no text is under 12 px and no tap target is under 24 px on the reader and statistics pages.
- **Light pages:** 0.4–0.85 MB transferred per page on phones, with DOMContentLoaded at 0.4–1.1 s.
- **Fast CI:** the test job takes about 2 minutes and the deploy about 30 seconds. The data counts held through five phases of changes.
- **Credits and contact notes,** `LICENSE`, `hreflang` pairs, the language switch, the redirect stubs (`book*.html` → `fahras_book*.html`) and dark mode all work.

### 8.2 Findings

| # | Priority | Finding | Evidence | Proposed fix |
| :-- | :-- | :-- | :-- | :-- |
| R1 | **High** | **The site is at 95.3 MB of its 100 MB budget** (`test_site_stays_small`). Phase 7 or a third book would break the build. | `data/quran_topics.db` is 33.1 MB. Its `topic_ayahs` table repeats the Ayah text (9.2 MB) and the topic title, parent and Surah name in each of its 36,197 rows. | Keep `topic_ayahs` as ids only, and rebuild the full columns in the existing `v_topic_ayahs` view with joins. **Measured: 33.1 → 12.3 MB** (the site drops to about 75 MB). Add a test that the view returns the same rows as today. |
| R2 | **High** | **The docs readers see are out of date.** | `README.md`: the version badge and the "latest release" download note say **v3.1.0** (latest is **v3.4.0**). `docs/HANDOFF.md` says Phase 5 is "on a local branch". This plan's header says "Phases 0 and 1 are done", and §2 still lists the 13 line-ending files. | Update the README (or read the version from one place), refresh `HANDOFF.md` at the end of every phase, and turn §2 into a dated baseline. |
| R3 | Medium | **The Book 2 reports were not moved to the shared styles.** | `reports/mujam_errata.html` and `reports/mujam_audit.html` have no `site.css`, no nav, no dark mode, a **190–230 px** pinned header on phones and 11.2–11.6 px text. The audit page loads **1.3 MB** of screenshots eagerly. | Apply `site.css`, the nav and `theme.js`; add `loading="lazy"` to the screenshots; add both pages to the smoke tests. |
| R4 | Medium | **Corrections to the Phase 6 inventory.** | See §8.3. | Approve the inventory with these changes. |
| R5 | Medium | **Nothing checks that the generated files match their generators.** The committed JSON, HTML and DB can drift from the scripts without any test failing. | `export_topics_with_ayahs.py` reproduces its JSON byte for byte, but no test checks this, and the other generators are unchecked. | One command, `python scripts/rebuild_all.py`, that runs every generator in order; a `--check` mode that fails if anything would change; and a CI step that runs it. |
| R6 | Medium | **A re-run of a failed deploy fails.** | Run `47521703650`: attempt 1 hit a temporary GitHub error, and "Re-run failed jobs" then found **two** `github-pages` artifacts. A manual run fixed it. | Name the artifact per attempt (`name: github-pages-${{ github.run_attempt }}`, the same name in `deploy-pages`), or document "re-run all jobs / Run workflow". |
| R7 | Low | **Page CSS is still duplicated.** | Inline `<style>`: `stats.html` vs `mujam_stats.html` **83%** identical (about 17 KB each, × 6 statistics pages); `index.html` vs `index_en.html` **97%** identical (26 KB each). | Move them into `assets/stats.css` and `assets/home.css`. |
| R8 | Low | **Social previews are missing on the Book 2 and newer pages.** | `og:` tags exist on the Book 1 pages but not on `mujam_book*`, `mujam_stats*`, `combined_stats*` or `developers*`. | Add the same `og:`/`twitter:` block. |
| R9 | Low | **Arabic pages mix digit styles.** | The Book 2 reader intro uses `744`, `10,585` and `6,187 / 6,236`, while the landing page uses `٦,٢٣٠`. | One rule per language: Arabic-Indic digits on Arabic pages (as Book 1 does), Western digits on English pages. |
| R10 | Low | **Book 2 page headers differ from the print.** | The printed Book 2 pages read «فهرس مواضيع القرآن الكريم» at the top of **both** columns (checked on the scan). The reader shows «فهرس…» and «معجم…» (`export_mujam_book.py`, about lines 410 and 446). | Owner decision: match the print, or keep the book name on purpose and say so in the notes. |
| R11 | Low | **Small chart labels on desktop.** | `.dist-count` is 10.9 px on the statistics pages at 1280 px. | Make it 12 px. |
| R12 | Low | **The Book 2 reader embeds its data.** | `mujam_book.html` and `mujam_book_en.html` each have 266 KB of inline JS data (2.3 MB per page). | Optional: load `data/mujam_curated.json` once, so both languages share the cache. |

### 8.3 Phase 6 inventory: review of the proposed list

| Item | Proposal | Review |
| :-- | :-- | :-- |
| `chunk1.jpg`, `__pycache__/` | Delete | ✅ They are **not tracked** by git (ignored by `.gitignore`), so deleting them only tidies the local folder. Nothing changes in the repository. |
| `screenshots/01_home_page.png`, `02_stats_overview.png`, `03_stats_top_ayahs.png`, `04_book_first_page_with_tags.png` | Delete | ✅ Nothing references them (the READMEs use the GIFs). They are also published today, so the site loses about 1 MB. |
| Root build scripts: `build_db.py`, `export_book_data.py`, `export_topics_with_ayahs.py`, `export_ayah_statistics.py`, `export_combined_statistics.py` | Move to `tools/` | ⚠️ **Put them in `scripts/`, not `tools/`.** They are the build pipeline (next to `build_site.py`), not extraction tools. Also move Book 2's build scripts (`build_mujam_curated.py`, `export_mujam_book.py`, `export_mujam_statistics.py`): they write public files but sit in the extraction workspace. `tests/test_book_generator.py` imports `export_book_data`, so update the imports. |
| Root extraction scripts: `run_pipeline.py`, `compare_extractions.py`, `build_golden_dataset.py` | Move to `tools/` | ✅ To `tools/fahras_extraction/` (Book 1). Book 2's extraction stays in its workspace. |
| `COMPARISON_REPORT.md` | Move to `docs/` | ⚠️ **`report.html` and `report_en.html` link to it, and `docs/` is not published**, so the site build would fail on a broken link. Move it to `reports/fahras_comparison.md` (next to `reports/mujam_*`) and update the links and `compare_extractions.py`. |
| `PROJECT_PRESENTATION.md` | Move to `docs/` | ✅ Nothing references it. |
| `quran_topics_index.md` | Move to `data/` | ✅ But update its links in `index.html`, `index_en.html`, `report.html` and `report_en.html`, the writers (`run_pipeline.py`, `build_golden_dataset.py`) and `scripts/build_site.py`. |
| `mujam_mawadi_alquran/PHASE_A_REVIEW_LOOP.html` (1.4 MB, published, unstyled) | — | ❓ Not on the list. It is a working page from the review; `reports/mujam_audit.html` links to it. Owner decision: keep it published and style it (R3), or keep it in the workspace only and change the link to its GitHub copy. |

### 8.4 Proposed order
1. **Phase 6**, with the §8.3 corrections, plus R5 (`rebuild_all.py --check`) because it belongs with the pipeline documentation.
2. **Phase 6b, the Review 2 fixes:** R1 (slim DB), R2 (docs), R3 (Book 2 reports), R6 (deploy re-run), then R7–R12 as time allows.
3. **Phase 7, the Combined Index.** R1 must land first, so its new JSON and DB fit the site budget.

### 8.5 Owner's answers (6 Dec 2026)
1. **Site budget (R1):** keep the 100 MB limit and shrink the DB. ✅ Done.
2. **`PHASE_A_REVIEW_LOOP.html`:** link to its GitHub copy *if readers can still reach it*. They cannot: GitHub shows an `.html` file as source code, and its raw link is served as plain text. **So it stays published on the site**, where it opens normally. The smaller DB leaves room for it.
3. **Book 2 page headers (R10):** keep «معجم…» as is. ✅ Closed, no change.

### 8.6 Status of the findings (PR "Review 2")

| # | Status | What changed |
| :-- | :-- | :-- |
| R1 | ✅ Done | `topic_ayahs` keeps ids and range flags only; `v_topic_ayahs` rebuilds the full row with joins. Its original 18 columns hash identically, and it gains `topic_title_search`. The statistics views read `parent_major` from `topics`. **DB 33.1 → 13.7 MB, site 95.3 → 75.9 MB.** Counts and the four statistics JSON files are unchanged. New test: `test_topic_ayahs_stores_links_only_and_view_restores_full_rows`. |
| R2 | ✅ Done | README badges read the version from GitHub; the download links go to `/releases/latest`. `HANDOFF.md` is rewritten for the current state. |
| R3 | ✅ Done | Both Book 2 reports load `assets/theme.js` (shared saved theme and system preference). Their header is not pinned on phones, small text is ≥ 12 px, the screenshots load lazily, and there is a home link. New smoke test. |
| R4 | ✅ Done | Approved Phase 6 clean-up & moves applied (`tools/`, `scripts/`, `reports/COMPARISON_REPORT.md`, `data/quran_topics_index.md`, `docs/PROJECT_PRESENTATION.md`, 4 unused PNGs removed). |
| R5 | ✅ Done | `scripts/rebuild_all.py` runs every generator in order; `--check` verifies all 10 generated text/JSON/HTML files + logical `quran_topics.db` digest; wired into CI and documented in `docs/PIPELINE.md`. |
| R6 | ✅ Done | The Pages artifact is named `github-pages-<run_attempt>`, so "Re-run failed jobs" works. |
| R7 | Open | Move the duplicated page CSS into `assets/stats.css` / `assets/home.css`. |
| R8 | ✅ Done | `og:`/`twitter:` tags on `mujam_book*` (through the generator), `mujam_stats*`, `combined_stats*` and `developers*`. |
| R9 | Open | One digit style per language on the Book 2 reader (generator change). |
| R10 | ✅ Closed | Owner: keep as is. |
| R11 | ✅ Done | Chart counts are at least 12 px on all six statistics pages; no overlap on the 41-column combined chart. |
| R12 | Open (optional) | Load `data/mujam_curated.json` instead of inlining it in both Book 2 reader pages. |
