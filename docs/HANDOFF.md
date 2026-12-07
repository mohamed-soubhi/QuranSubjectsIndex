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
| **Review 2** (plan §8): R1 slim DB, R2 docs, R3 Book 2 reports, R6 deploy re-run, R8 link previews, R11 chart labels, plus the Phase 7 plan | Done, merged on `main` (PR #8, `273c6ea`) |
| **6 Clean-up, `docs/PIPELINE.md`, skill, requirements split, R4 & R5** | Done, merged & live (PR #9, #10; v3.5.0, v3.5.1) |
| **7 Combined Index (الفهرس المجمع)** | **Stage 7a complete** on `feat/phase-7a-combined-index-matching` (PR #11: `scripts/combined_index/match_topics.py`, `reports/combined_index_candidates.json` & `.html`, plus review fixes G1–G5). Waiting on owner answers to `COMBINED_INDEX_PLAN.md` §10 before Stage 7b. |

**Live site:** https://mohamed-soubhi.github.io/QuranSubjectsIndex/
**Checks:** 228 tests, `scripts/rebuild_all.py --check`, and all pre-commit hooks pass. Heavy LFS downloads (`quran_topics.db`, `quran_topics_with_ayahs.json`, 140 MB `muallim-tajwid.pdf`) are linked to GitHub Releases (`/releases/latest/download/...`) so visitor downloads never consume Git LFS bandwidth; the two small PDFs (`BOOK_27464_1.pdf` 14.3 MB & Book 2 5.9 MB PDF) stay on Pages for inline browser viewing (`_site/` is 44.3 MB, limit 60 MB, `test_site_stays_small`), and every `EXTERNAL_FILES` path is verified on disk during build.
**Data counts (must not change unless a phase means to):** Book 1 1,292 topics / 18,521 links / 5,534 Ayahs · Book 2 868 / 17,676 / 6,187 · combined 6,230 of 6,236 Ayahs · `topic_ayahs` 36,197 rows.

### Things the next agent must know
- **`topic_ayahs` stores links only** (since Review 2). Read the Ayah text, topic title, parents, level, page and Surah names from **`v_topic_ayahs`**, never from `topic_ayahs`. A test keeps the table slim.
- **Script layout (since Phase 6):** public data/HTML/DB/site generators live in `scripts/` (run `PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check` to verify zero drift); Book 1 extraction scripts live in `tools/`; Book 2 curation (`build_mujam_curated.py`) stays in `mujam_mawadi_alquran/`.
- **Every public file must be listed in `scripts/build_site.py`** (`PUBLIC_FILES` / `PUBLIC_DIRS`), or the build fails on a broken link. Files moved to `docs/` are **not** published.
- **Deploys:** if one fails on a temporary GitHub error, "Re-run failed jobs" now works (the artifact is named per attempt).
- **`PHASE_A_REVIEW_LOOP.html` stays published** (owner decision, §8.5): GitHub cannot show it as a page.

---

## 2. Next Steps (in order)

1. **Merge PR #11** (`feat/phase-7a-combined-index-matching`, including G1–G5 review fixes) once owner approves and CI passes.
2. **Remaining Review 2 items** (low priority, plan §8.6): R7 shared stats/home CSS, R9 one digit style per language on the Book 2 reader, R12 optional.
3. **Phase 7 (the Combined Index): stage 7a v2 next.** Follow [`COMBINE_METHODOLOGY.md`](COMBINE_METHODOLOGY.md) (منهجية الدمج), the binding rules approved on 7 Dec 2026. Implement its §11 checklist before any review (7b). All owner questions are answered: the owner reviews (with an optional `scholar_review` annotation), the English name is "Combined Index", and `combined_index.db` has no Quran text.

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
- **Combined Index (الفهرس المجمع):** the source books are never edited. Topics are related with SKOS relations, and only `exactMatch` merges. There are no chains: at most one topic per book in a merge group. Name lists match by name only. When in doubt, keep topics separate. Only reviewed decisions are published. See `docs/COMBINE_METHODOLOGY.md`.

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
