---
name: add-index-book
description: End-to-end workflow for onboarding a new printed Quranic thematic index book (Book 3+) into QuranSubjectsIndex with full multi-model verification, editorial errata tracking, multi-book SQLite/JSON/HTML generation, bilingual UI, and Marqoom + Playwright quality gates.
---

# Skill: Add a New Quranic Thematic Index Book (`book_N`)

Use this skill when adding a new printed thematic index of the Quran to `QuranSubjectsIndex` (following the exact architecture established for `book_1` *Fahras* and `book_2` *Mujam*).

---

## Core Non-Negotiable Rules

1. **Canonical Quranic Standard:** `riwayah: hafs_an_asim`, Kufi count (**114 Surahs**, **6,236 Ayahs**), `RasmUthmani` text from `data/quran_text_hafs.json`.
2. **Editorial Integrity (Zero Silent Edits):**
   - Preserve the printed Arabic book text, headings, and citations verbatim.
   - Never translate printed Arabic topic titles or Ayah text on English pages — translate UI chrome, Surah names, counts, and explanations only.
   - Log visually verified OCR/parser corrections in `extraction_fixes` and confirmed printed-book misprints/duplicates in `errata`.
3. **Slim Database Contract (R1):**
   - `topic_ayahs` stores link IDs and range flags only. Never duplicate Ayah text, Surah names, or topic titles into `topic_ayahs`; read enriched rows via `v_topic_ayahs`.
4. **Site Size Budget:** Keep the deployable `_site/` bundle under **100 MB** (`tests/test_build_site.py::test_site_stays_small`). If the raw PDF scan is large (`> 20 MB`), add it to `EXTERNAL_FILES` in `scripts/build_site.py` so Pages links to its GitHub raw copy instead of bundling it.
5. **Marqoom & Terminology Compliance:** Follow Marqoom English terminology (`Quran`, `Tajwid`, `Muallim`, `Ayah` / `Ayahs`, `Surah` / `Surahs`, `riwayah: hafs_an_asim`, `RasmUthmani`) across all English strings, docs, and Python code. Pass `pre-commit run --all-files` with 0 errors.

---

## Step-by-Step Onboarding Checklist

### Phase A — Workspace, Extraction & Verification
1. Create a dedicated workspace folder `<book_slug>/` (git-ignored from `_site/` by `scripts/build_site.py`).
2. Store the source PDF (use Git LFS if `> 10 MB`; exclude huge raw scans from CI `LFS_EXCLUDE` in `.github/workflows/pages.yml` and add them to `EXTERNAL_FILES` in `scripts/build_site.py`).
3. Run at least **two independent model extractions** on rendered page images (200–220 DPI), preserving page number, column (`right` / `left`), hierarchy (`bab` / `fasl` / `section` / `topic`), and raw printed Surah/Ayah references.
4. Validate every citation against `src/quran_metadata.py` (`validate_reference`, `validate_ayah_range`).
5. Triage every discrepancy and out-of-bounds citation by inspecting the rendered page scan:
   - Record human decisions in `<book_slug>/phase_a_decisions.json`.
   - Separate `extraction_fixes` (OCR errors corrected to match print) from `errata` (confirmed printed-book errors preserved faithfully with annotations).
   - Generate public HTML audit & errata reports in `reports/<book_slug>_audit.html` and `reports/<book_slug>_errata.html` using shared `assets/site.css` and `assets/theme.js` (lazy-load any evidence screenshots).

### Phase B — Curated Dataset & Generators
1. Write `<book_slug>/build_<book_slug>_curated.py` to produce `data/<book_slug>_curated.json` deterministically from the frozen extraction + `phase_a_decisions.json`.
   - Include standard metadata: `riwayah: "hafs_an_asim"`, `total_surahs: 114`, `total_ayahs: 6236`, `topics[]`, `errata[]`, `extraction_fixes[]`.
2. Add two public generators under `scripts/` (computing `REPO_ROOT = Path(__file__).resolve().parent.parent`):
   - `scripts/export_<book_slug>_book.py` → generates `data/<book_slug>_curated.md`, `<book_slug>_book.html`, and `<book_slug>_book_en.html`.
     - Must use shared `assets/site.css` (self-hosted fonts + dark mode with warm cream printed leaves + mobile 1-column layout + bottom bar + bottom-sheet popover), `assets/theme.js`, and `assets/quran-meta.js`.
     - Include canonical URL, `hreflang` pairs (`ar`/`en`), `og:`/`twitter:` social preview tags, credits, and GitHub Issues contact note.
   - `scripts/export_<book_slug>_statistics.py` → generates `data/<book_slug>_ayah_statistics.json`.
3. Wire `book_N` into the multi-book pipeline:
   - `scripts/build_db.py`: register `book_N` in `books`, ingest its `topics`, `surah_references`, `ayah_entries`, slim `topic_ayahs`, `errata`, and `extraction_fixes`, and invoke `generate_<book_slug>_statistics()` + `generate_combined_statistics()`.
   - `scripts/export_combined_statistics.py`: include `book_N` in cross-book union, overlap matrix, and coverage metrics.
   - `scripts/rebuild_all.py`: add the new generator(s) to `GENERATORS` and their outputs to `TEXT_OUTPUTS` so `rebuild_all.py --check` enforces zero drift in CI.
   - **Combined Index (الفهرس المجمع):** match `book_N` against the existing books only by the rules in `docs/COMBINE_METHODOLOGY.md` (SKOS relations, no merge chains, name lists matched by name only, review by tier). Never merge without a recorded human decision in `data/combined_index_decisions.json`.

### Phase C — Site Integration (Bilingual AR & EN)
1. Create `<book_slug>_stats.html` and `<book_slug>_stats_en.html` reusing `assets/site.css`, `assets/theme.js`, `assets/stats.js`, `assets/ayah-popover.js`, and the stats scope switcher.
2. Update `assets/explorer.js`, `index.html`, and `index_en.html`:
   - Add a showcase card with verified counts, credits, and links to reader/stats/errata.
   - Load `data/<book_slug>_curated.json` into the unified explorer after first paint, add a book filter chip and badge color token in `assets/site.css`, and ensure popover tags show the book badge.
3. Update `developers.html` / `developers_en.html` (downloads table, schema notes, reports grid, rebuild commands), `sitemap.xml`, `README.md`, `README_EN.md`, and `scripts/build_site.py` (if any new companion files need publishing).

### Phase D — Automated Tests & Verification Gates
1. Add dataset integrity tests in `tests/test_<book_slug>_curated.py` (topic counts, valid citations, errata/fixes counts, no silent drops).
2. Update `tests/test_db.py` (verify `book_N` row counts, `v_topic_ayahs` joins, slim `topic_ayahs` columns, and FTS5 search).
3. Add `<book_slug>_book.html`, `<book_slug>_book_en.html`, `<book_slug>_stats.html`, `<book_slug>_stats_en.html`, and `reports/<book_slug>_*.html` to `tests/test_site_smoke.py` and `tests/test_build_site.py`.
4. Run every gate before committing or opening a PR:
   ```bash
   PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check
   pre-commit run --all-files
   pytest -q
   python scripts/build_site.py
   ```
5. Visually check desktop (`1280×800`) and phone (`390×844`) screenshots in both **light** and **dark** mode:
   - Zero console/page errors, zero horizontal overflow, zero external font requests.
   - Pinned mobile top chrome `<= 110 px`, `.a-ref` tap target height `>= 32 px`, bottom-sheet popover opens/closes cleanly and restores focus.
   - Warm cream printed book leaf preserved in dark mode.
6. Update `docs/HANDOFF.md` and `docs/PIPELINE.md` with the verified counts and commands.
