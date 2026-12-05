# Handoff: Review Follow-up Work

**Last updated:** 4 Dec 2026
**Read first:** [`IMPROVEMENT_PLAN.md`](IMPROVEMENT_PLAN.md) is the approved plan (phases, target URLs, quality gates). This file tracks where the work stands, what the next agent must know, and what to do next.

---

## 1. Where Things Stand

| Item | State |
| :-- | :-- |
| Branch | `feat/phase-4-bottom-sheet-popover` (from `main` `b27602f`, release `v3.2.0`) |
| Pull request | PR #1 (`b56131d`), PR #2 (`8537b4c`, `v3.0.0`), PR #3 (`55aee7f`, `v3.1.0`), PR #4 (`b27602f`, `v3.2.0`) all merged & live verified. Phase 4 bottom-sheet popover ready on its own branch with 390×844 screenshots & recording for owner review before pushing/merging. |
| Phase 0 (line endings) | Done, commit `965217c` |
| Phase 1 (fast deploy and CI) | Done & deployed on `main` (`b56131d`, live site verified) |
| Phase 2 (Book 2 & combined stats in main site) | Done & deployed on `main` (`8537b4c`, released as `v3.0.0`) |
| Phase 2b (English pages for Book 2 & combined stats + README GIF demos) | Done & deployed on `main` (`55aee7f`, released as `v3.1.0`) |
| Phase 3 (Shared `assets/site.css` + `developers.html` / `developers_en.html` + clean book toolbars) | Done & deployed on `main` (`b27602f`, released as `v3.2.0`) |
| Phase 4a (Bottom-sheet popover #5, #12) | Done on `feat/phase-4-bottom-sheet-popover`: mobile bottom sheet (`<=640px`), blurred scrim backdrop, swipe-down dismiss, scroll-lock, `aria-modal`, Tab trap, and focus restoration across `assets/ayah-popover.js` and `mujam_book*.html` (206 tests passed). Pending owner visual review before merging. |
| Phase 4b (remaining mobile UX), Phases 5, 6 | Not started |

### What Phase 0 and 1 changed
- `.gitattributes`: `* text=auto`; text files are stored with LF.
- `scripts/build_site.py`: builds `_site/` from an explicit list of public files (94.4 MB, 51 files).
  - Stamps `?v=<commit>` on every `assets/*.js|css` URL.
  - Rewrites links to the 140 MB Book 2 scan `mujam_mawadi_alquran/muallim-tajwid.pdf` to its GitHub copy (`EXTERNAL_FILES`).
  - Fails on Git LFS pointer files and on links to files missing from the site.
  - **When you add, move or rename a public page or file, update `PUBLIC_FILES` / `PUBLIC_DIRS` there**, or the build fails with "Links to files missing from the site".
- `.github/workflows/pages.yml`:
  - The `test` job runs on every push and pull request: pre-commit `--all-files`, then `pytest` with Playwright Chromium.
  - The `deploy` job has `needs: test`, runs only on `main`, and uploads `_site/`.
  - Both jobs run `git lfs pull --exclude=mujam_mawadi_alquran/muallim-tajwid.pdf`.
- `tests/test_build_site.py`: 8 tests. Full suite: **174 passed** locally and on CI.
- `export_topics_with_ayahs.py`: Marqoom names (`surah_number`, `RasmUthmani`). `data/quran_topics_with_ayahs.json` was regenerated; only `metadata.script` changed.
- `requirements.txt`: added `beautifulsoup4`.

---

## 2. Next Steps (in order)

### Step 1: Merge and verify the first deploy
1. Wait for the owner to merge PR #1. **Do not merge it yourself.**
2. Watch the run on `main`: `gh run list --branch main --limit 1`, then `gh run watch <id>`.
3. Check the live site at https://mohamed-soubhi.github.io/QuranSubjectsIndex/:
   - `index.html`, `book.html`, `stats.html`, `combined_stats.html` and `mujam_mawadi_alquran/mujam_book.html` load with no console errors.
   - Script URLs carry `?v=<8-char commit>`.
   - The Book 2 "original scan" link opens `github.com/.../raw/main/mujam_mawadi_alquran/muallim-tajwid.pdf`.
   - `data/quran_topics.db` downloads as a real SQLite file (starts with `SQLite format 3`), not an LFS pointer.
4. If the deploy fails, fix it on a new branch with a pull request.

### Step 2: Phase 2, Book 2 and combined statistics in the main site
Create a new branch from the updated `main`, for example `feat/phase-2-book2-integration`. The tasks are in plan §4, Phase 2. Groundwork already gathered:

**Generators and where they write** (all must change when pages move to the §3 URLs `mujam.html`, `mujam_stats.html`):

| Script | Output | Hard-coded links to update |
| :-- | :-- | :-- |
| `mujam_mawadi_alquran/export_mujam_book.py` | `mujam_mawadi_alquran/mujam_book.html` (`OUT_HTML`, line 30), `mujam_curated.md` | nav links at about lines 1022–1023, JSON download at about line 1068, stats deep link at about line 1236 |
| `mujam_mawadi_alquran/export_mujam_statistics.py` | `mujam_mawadi_alquran/mujam_ayah_statistics.json` | — |
| `mujam_mawadi_alquran/build_mujam_curated.py` | `mujam_mawadi_alquran/mujam_curated.json` | — |
| `export_combined_statistics.py` | `data/combined_ayah_statistics.json` | `book_html` / `stats_html` at about lines 290–291 |
| `build_db.py` | `data/quran_topics.db` | Book 2 source paths at about lines 255–257 (the `books` table) |

- `tests/test_mujam_curated.py:273` checks for `href="muallim-tajwid.pdf"` in the source page. Keep it consistent if the page moves, because the relative path changes.
- Book 2 pages read the Quran text through a config path (`quranTextUrl: '../data/quran_text_hafs.json'`). Fix the `../` prefixes when the pages move to the root.

**Explorer (`assets/explorer.js`)** loads only Book 1 today:
- `loadData()` at about line 188 fetches `data/quran_topics.json`, and `renderTopics()` at about line 242 builds the cards.
- The two books' data have different shapes, so normalize Book 2 into Book 1's card shape when loading:

| Field | Book 1 (`data/quran_topics.json` → `topics[]`) | Book 2 (`mujam_curated.json` → `topics[]`, 868 items) |
| :-- | :-- | :-- |
| Title | `title` | `title` |
| Level | `level`: `major_topic` / `section` / `subtopic` | `kind`: `bab` 14, `fasl` 7, `section` 33, `letter` 183, `number` 628, `other` 3 |
| Page and column | `page_number`, `column` | `page`, `column` |
| Ayah references | `references: [{surah_number, ayahs: [n or [from, to]]}]` | `refs: [{surah_number, ayah_from, ayah_to, valid}]` |
| Parents | computed in `loadData()` | `parent` (id) and `path` (list of titles) |

- Add a `book` field (`book_1` / `book_2`), a book badge on each card, and book filter chips (الكل / الفهرس / المعجم) with counts.
- Book 2 result links go to the Book 2 reader, with `?page=&tid=`; the deep link is supported at about line 1407 of `export_mujam_book.py`.
- Load Book 2 data after first paint.

**Facts to keep exact** (check them against the DB, never by hand):
- Book 1 (fahras): 1,292 topics, 18,521 links, 5,534 Ayahs.
- Book 2 (mujam, author محمد فايز كامل, reviewer د. علي أبو الخير): 868 topics, 17,676 links, 6,187 Ayahs.
- Combined: **6,230 of 6,236 Ayahs**.

Then do Phase 2b (English pages) and Phases 3–6 as the plan lists them, one branch and one pull request per phase.

---

## 3. Owner's Decisions and Preferences

- The review report with the owner's comments: https://claude.ai/artifact/QNe6HcnDUcZGUjM1VLw56M. All 20 findings are accepted. The comments are saved in its `notes` db collection, with doc ids `f1`–`f20`, `m-book`, `m-popover`, `m-stats` and `m-home`.
- **Credits (f2):** each book gets a note that its authors could not be reached, inviting them and readers to get in touch through GitHub Issues.
- **Mobile (f4):** one column on phones. The JSON and DB keep the printed book's layout (page and column).
- **Bottom sheet (f5):** build it on its own branch and show the owner phone screenshots and a short recording **before** merging.
- **Developers tab (m-book):** the statistics stay in the main menu. The checks reports and the DB/JSON downloads move to `developers.html`.
- **Clean-up (f14):** list every file proposed for deletion with a reason, and **delete nothing until the owner approves the list**.
- **Explorer:** searches all books by default, with a book flag on each result.
- **English:** Book 2 launches in Arabic first; the English pages follow in Phase 2b. As on Book 1's English pages, printed Arabic text is never translated in place.
- **Git:** commit locally freely, ask before pushing a new branch or opening a pull request, and never merge. The owner merges.

---

## 4. Environment Gotchas (Windows)

- **Pre-commit:** `.git/hooks/pre-commit` points at a WSL venv. It still works from Windows because `pre-commit` is now installed for the Windows Python (`python -m pip install "pre-commit>=4.0.0"`).
  - Commit from Windows, not WSL (line-ending stash risk).
  - Never use `--no-verify`.
- **Run the whole suite before pushing:** `pre-commit run --all-files`. The commit hook only checks changed files, and CI checks every file.
- **Arabic output:** printing Arabic from Python crashes the Windows console (cp1252). Write to a file or print `ascii(...)`. `PYTHONIOENCODING` is ignored under `python -I`.
- **LFS files:** `data/quran_topics.db`, `data/quran_topics_with_ayahs.json`, `BOOK_27464_1.pdf` and the Book 2 PDFs are in Git LFS. `git diff` on them only shows the pointer, so compare the content with Python instead.
  - `export_topics_with_ayahs.py` reproduces its JSON byte for byte, so regenerating is safe.
- **Two Book 2 PDFs:** `muallim-tajwid.pdf` is the **140 MB** scan (linked from GitHub). `muallim-tajwid معجم مواضيع القرأن.pdf` is **6 MB** and is published.
  - Plan §6 and older notes say "147 MB"; that figure is wrong.
- **Local build:** `python scripts/build_site.py` empties `_site/` rather than deleting it, so it works while a terminal is open inside it. `_site/` is git-ignored.
- **Tests:** about 65 s locally. Playwright smoke tests need Chromium (`python -m playwright install chromium`).
- **Phone checks:** use Playwright at 390 × 844. The earlier audit found no horizontal overflow, a 325 px sticky header on the book page, the stats popover running off screen, and the home search box 1.7 screens down. These are the Phase 4 targets.
