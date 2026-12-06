# Handoff: Review Follow-up Work

**Last updated:** 6 Dec 2026
**Read first:** [`IMPROVEMENT_PLAN.md`](IMPROVEMENT_PLAN.md) is the approved plan (phases, target URLs, quality gates, and §8 Review 2). [`COMBINED_INDEX_PLAN.md`](COMBINED_INDEX_PLAN.md) is the future Phase 7. This file tracks where the work stands and what the next agent must know. **Update it at the end of every phase.**

---

## 1. Where Things Stand

| Phase | State |
| :-- | :-- |
| 0 Line endings · 1 Fast deploy and CI | Done, live (PR #1) |
| 2 Book 2 in the main site · 2b English pages | Done, live (PR #2, #3; v3.0.0, v3.1.0) |
| 3 Shared CSS and Developers page | Done, live (PR #4; v3.2.0) |
| 4 Mobile (bottom sheet, readers, stats) | Done, live (PR #5, #6; v3.3.0) |
| 5 Fonts and dark mode | Done, live (PR #7; v3.4.0) |
| **Review 2** (plan §8): R1 slim DB, R2 docs, R3 Book 2 reports, R6 deploy re-run, R8 link previews, R11 chart labels, plus the Phase 7 plan | **PR open** on branch `review-2` |
| 6 Clean-up, `docs/PIPELINE.md`, skill, requirements split | Inventory approved with the §8.3 corrections. **Start it from `main` after the Review 2 PR is merged.** |
| 7 Combined Index (الفهرس المجمع) | Planned in `COMBINED_INDEX_PLAN.md`; starts after Phase 6 |

**Live site:** https://mohamed-soubhi.github.io/QuranSubjectsIndex/
**Checks on `main` + Review 2:** 221 tests and all pre-commit hooks pass. The site is 75.9 MB (limit 100 MB, `test_site_stays_small`).
**Data counts (must not change unless a phase means to):** Book 1 1,292 topics / 18,521 links / 5,534 Ayahs · Book 2 868 / 17,676 / 6,187 · combined 6,230 of 6,236 Ayahs · `topic_ayahs` 36,197 rows.

### Things the next agent must know
- **`topic_ayahs` stores links only** (since Review 2). Read the Ayah text, topic title, parents, level, page and Surah names from **`v_topic_ayahs`**, never from `topic_ayahs`. A test keeps the table slim.
- **Every public file must be listed in `scripts/build_site.py`** (`PUBLIC_FILES` / `PUBLIC_DIRS`), or the build fails on a broken link. Files moved to `docs/` are **not** published.
- **Deploys:** if one fails on a temporary GitHub error, "Re-run failed jobs" now works (the artifact is named per attempt).
- **`PHASE_A_REVIEW_LOOP.html` stays published** (owner decision, §8.5): GitHub cannot show it as a page.

---

## 2. Next Steps (in order)

1. **Owner merges the Review 2 PR.** Then check that the deploy run on `main` succeeds and the live DB downloads as a real SQLite file of about 13.7 MB.
2. **Phase 6** (other agent), from the updated `main`:
   - Clean-up and moves as approved, following plan §8.3: build scripts to `scripts/`, extraction scripts to `tools/`, `COMPARISON_REPORT.md` to `reports/`, `quran_topics_index.md` to `data/`, `PROJECT_PRESENTATION.md` to `docs/`. Update every link, import and `build_site.py`.
   - `docs/PIPELINE.md`, `.claude/skills/add-index-book/SKILL.md`, the `requirements-dev.txt` split and CI version pinning.
   - **R5:** `scripts/rebuild_all.py` runs every generator in order; `--check` fails if any committed file would change; CI runs it.
   - R6 (the deploy artifact name) is **already done** in Review 2; do not redo it.
3. **Remaining Review 2 items** (low priority, plan §8.6): R7 shared stats/home CSS, R9 one digit style per language on the Book 2 reader, R12 optional.
4. **Phase 7, the Combined Index:** `COMBINED_INDEX_PLAN.md`. The owner answers its §10 questions before stage 7b.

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
- **Review 2 answers (6 Dec 2026):** keep the 100 MB site limit and shrink the DB; keep `PHASE_A_REVIEW_LOOP.html` on the site (GitHub cannot show it as a page); keep «معجم…» in the Book 2 page header.
- **Combined Index (الفهرس المجمع):** a future feature (Phase 7). The source books are never edited, and every merge is a human-reviewed, recorded decision.

---

## 4. Environment Gotchas (Windows)

- **Pre-commit:** `.git/hooks/pre-commit` points at a WSL venv. It still works from Windows because `pre-commit` is now installed for the Windows Python (`python -m pip install "pre-commit>=4.0.0"`).
  - Commit from Windows, not WSL (line-ending stash risk).
  - Never use `--no-verify`.
- **Run the whole suite before pushing:** `pre-commit run --all-files`. The commit hook only checks changed files, and CI checks every file.
- **Arabic output:** printing Arabic from Python crashes the Windows console (cp1252). Run generators with `PYTHONIOENCODING=utf-8` (for example `PYTHONIOENCODING=utf-8 python build_db.py`), or write to a file / print `ascii(...)`. `PYTHONIOENCODING` is ignored under `python -I`.
- **LFS files:** `data/quran_topics.db`, `data/quran_topics_with_ayahs.json`, `BOOK_27464_1.pdf` and the Book 2 PDFs are in Git LFS. `git diff` on them only shows the pointer, so compare the content with Python instead.
  - `export_topics_with_ayahs.py`, `build_db.py` (its four statistics JSON files) and `export_mujam_book.py` reproduce their committed output exactly, so regenerating is safe; check `git status` afterwards.
- **Two Book 2 PDFs:** `muallim-tajwid.pdf` is the **140 MB** scan (linked from GitHub). `muallim-tajwid معجم مواضيع القرأن.pdf` is **6 MB** and is published.
- **Local build:** `python scripts/build_site.py` empties `_site/` rather than deleting it, so it works while a terminal is open inside it. `_site/` is git-ignored.
- **Tests:** about 1.5–3.5 minutes locally, about 2 minutes on CI. Playwright smoke tests need Chromium (`python -m playwright install chromium`).
- **Phone checks:** use Playwright at 390 × 844, light and dark. Review 2 found no errors or overflow on any page; pinned headers are 54–64 px.
