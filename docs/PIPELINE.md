# QuranSubjectsIndex — End-to-End Pipeline & Build Runbook

**Last updated:** 6 Dec 2026  
**Canonical standard:** `riwayah: hafs_an_asim` (Kufi Ayah count: **114 Surahs**, **6,236 Ayahs**, `RasmUthmani` text).

This document is the complete, reproducible engineering runbook for every stage of the repository: **extract → verify → curate → build → test → publish**.

---

## 1. Repository Layout

| Directory | Purpose | Published to GitHub Pages? |
| :--- | :--- | :---: |
| `/` (root `*.html`, `favicon.svg`, `sitemap.xml`, `robots.txt`, `BOOK_27464_1.pdf`) | Public bilingual pages (16 content pages + 2 legacy redirects + `404.html`) and Book 1 PDF | Yes (`scripts/build_site.py`) |
| `assets/` | Shared CSS (`site.css`), self-hosted `woff2` fonts (`assets/fonts/`), theme controller (`theme.js`), explorer, book reader, stats, and Ayah popover JS | Yes |
| `data/` | Curated book JSONs, full-text JSON, Markdown exports (`quran_topics_index.md`, `mujam_curated.md`), 3 statistics JSONs, Hafs Quran text, and unified SQLite DB (`quran_topics.db`, 13.7 MB) | Yes (except `data/cache/`, `data/columns/`) |
| `reports/` | Public audit, errata, and comparison reports (`COMPARISON_REPORT.md`, `mujam_audit.html`, `mujam_errata.html`) | Yes |
| `screenshots/` | 3 animated README GIFs (kept out of `_site/`) + 3 Book 2 audit evidence PNGs (published for `reports/mujam_*.html`) | Audit PNGs only |
| `scripts/` | Deterministic data, HTML, SQLite DB, rebuild-check, and Pages site builders | No |
| `tools/` | Book 1 extraction, multi-model comparison, and golden-dataset synthesis scripts | No |
| `src/` | Shared Python library (Arabic normalization, Kufi Surah/Ayah validator, SQLite query helpers, Basmalah stripping, formatters) | No |
| `mujam_mawadi_alquran/` | Book 2 curation workspace (`build_mujam_curated.py`, `phase_a_decisions.json`, audit companions, 6 MB PDF, and 140 MB scan linked from GitHub) | Selected companion files only (see `scripts/build_site.py`) |
| `claude-extraction/`, `gemini-extract/` | Archived raw model extractions for Book 1 | No |
| `docs/` | Engineering plans, handoff notes, and this runbook (`IMPROVEMENT_PLAN.md`, `HANDOFF.md`, `PIPELINE.md`, `COMBINED_INDEX_PLAN.md`, `UNTAGGED_AYAHS_VERIFICATION_REPORT.md`) | No |
| `tests/` | Automated unit, DB, Marqoom, build-site, and Playwright browser smoke tests (`221+` tests) | No |

---

## 2. Environment Setup

```bash
# 1. Install pinned runtime + test/lint dependencies
python -m pip install -r requirements-dev.txt

# 2. Install Chromium for Playwright browser smoke tests
python -m playwright install chromium

# 3. Pull Git LFS assets (optionally skipping the 140 MB Book 2 raw scan)
git lfs pull --exclude=mujam_mawadi_alquran/muallim-tajwid.pdf
```

> **Windows note:** Always set `PYTHONIOENCODING=utf-8` (or run Python with `-X utf8`) when invoking scripts that print Arabic titles to stdout. Always commit from Windows (never WSL) and never bypass hooks with `--no-verify`.

---

## 3. Book 1 Pipeline — *Fahras Mawadi Al-Quran* (`book_1`)

Source: `BOOK_27464_1.pdf` (48 printed index pages, PDF pages 2–49, dual-column RTL layout with red Surah numbers and black Ayah numbers).

### Stage 3.1 — Extract
Three independent model runs were performed on PDF pages 2–49:
1. **Claude visual OCR** → `claude-extraction/quran_index.json` + `claude-extraction/quran_index.html` (full-page dual-column layout with explicit `right`/`left` column tagging).
2. **Gemini visual OCR** → `gemini-extract/quran_index_p2_p49.json`.
3. **Local Ollama / DeepSeek vision pipeline** (physical column slicing via `src/page_preprocessor.py` + color-aware prompting via `src/extractor.py`):
   ```bash
   PYTHONIOENCODING=utf-8 python tools/run_pipeline.py --start 2 --end 49
   ```

### Stage 3.2 — Verify & Compare
Cross-compare all three extractions against canonical Kufi Surah/Ayah bounds (`src/quran_metadata.py`) and regenerate `reports/COMPARISON_REPORT.md`:
```bash
PYTHONIOENCODING=utf-8 python tools/compare_extractions.py
```
Result: Claude achieved **99.992% canonical validity** (only 1 out-of-bounds citation, Surah 77:78 on page 25, confirmed by visual PDF inspection to be an authentic printed misprint in the source book).

### Stage 3.3 — Curate Golden Dataset
Normalize the verified Claude extraction into Marqoom-compliant JSON (`data/quran_topics.json`) and Markdown (`data/quran_topics_index.md`):
```bash
PYTHONIOENCODING=utf-8 python tools/build_golden_dataset.py
```

### Stage 3.4 — Build Book 1 Public Outputs
```bash
# Splices generated <main id="bookPages"> & <select id="pageSelect"> into fahras_book*.html
# and writes data/quran_topics_book.json
python scripts/export_book_data.py

# Embeds full RasmUthmani Ayah text into data/quran_topics_with_ayahs.json (17.54 MB)
python scripts/export_topics_with_ayahs.py

# Computes Book 1 per-Ayah & per-Surah statistics -> data/quran_ayah_statistics.json
python scripts/export_ayah_statistics.py
```

Verified Book 1 counts: **1,292 topics** (1,126 citing), **12,696 citations**, **18,521 Ayah mappings**, **5,534 / 6,236 Ayahs (88.74%)**, **1 confirmed source erratum**.

---

## 4. Book 2 Pipeline — *Mujam Mawadi Al-Quran* (`book_2`)

Source: `mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf` (6 MB published edition, 32 pages; full 140 MB scan kept at `mujam_mawadi_alquran/muallim-tajwid.pdf` and linked from GitHub rather than copied into `_site/`).  
Author: محمد فايز كامل · Reviewer: د. علي أبو الخير.

### Stage 4.1 — Extract & Multi-Model Audit
Two independent extractions (AGY & Claude workspaces under `mujam_mawadi_alquran/`) were diffed and visually verified at 220 DPI against the printed book scans. Every discrepancy was triaged in `mujam_mawadi_alquran/PHASE_A_REVIEW_LOOP.html` and recorded in `mujam_mawadi_alquran/phase_a_decisions.json`:
- **30 confirmed printed-book errata** (preserved verbatim as printed, annotated transparently in `errata`).
- **12 visually verified OCR/parser fixes** (recorded in `extraction_fixes`).

### Stage 4.2 — Curate
Rebuild `data/mujam_curated.json` from the frozen baseline and recorded Phase A human decisions:
```bash
PYTHONIOENCODING=utf-8 python mujam_mawadi_alquran/build_mujam_curated.py
```

### Stage 4.3 — Build Book 2 Public Outputs
```bash
# Generates data/mujam_curated.md, mujam_book.html, and mujam_book_en.html
python scripts/export_mujam_book.py

# Generates data/mujam_ayah_statistics.json
python scripts/export_mujam_statistics.py
```

Verified Book 2 counts: **868 topics** (744 citing across 14 Abwab), **10,584 citations**, **17,676 Ayah mappings**, **6,187 / 6,236 Ayahs (99.21%)**, **30 errata**, **12 extraction fixes**.

---

## 5. Combined Multi-Book Build & Drift Verification (`scripts/rebuild_all.py`)

### Unified Multi-Book Database & Combined Statistics
```bash
# Builds data/quran_topics.db (13.7 MB, slim link-only topic_ayahs + v_topic_ayahs join view + FTS5)
# and refreshes quran_topics_with_ayahs.json + all 3 statistics JSON files
PYTHONIOENCODING=utf-8 python scripts/build_db.py
```
- **Schema rule (Review 2 / R1):** `topic_ayahs` stores foreign keys and range flags only (`36,197` rows). Always query full Ayah text, topic titles, parent hierarchy, and Surah names through **`v_topic_ayahs`**, never by duplicating columns in `topic_ayahs`.
- Verified combined coverage: **6,230 / 6,236 Ayahs (99.90%)** (`5,491` shared, `43` Book 1 only, `696` Book 2 only, `6` universally untagged — verified in `docs/UNTAGGED_AYAHS_VERIFICATION_REPORT.md`).

### Single-Command Rebuild & CI Drift Check (R5)
Run every public generator in exact dependency order:
```bash
PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py
```
Verify that all 10 committed JSON/HTML/Markdown generated outputs and the logical schema/rows/views of `data/quran_topics.db` match their generators with zero drift (leaving the working tree untouched):
```bash
PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check
```
This `--check` command runs automatically in CI on every push and pull request.

---

## 6. Quality Gates & Publishing

### Local Verification Gates (Required Before Every PR)
```bash
# 1. Confirm generated files match their generators (R5)
PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check

# 2. Marqoom linters (quranic-data, quranic-terminology) + JS syntax check (node --check)
pre-commit run --all-files

# 3. Full automated suite (unit, DB schema/views, generator parity, build_site, Playwright desktop & 390x844 mobile smoke tests)
pytest -q

# 4. Build deployable GitHub Pages bundle into _site/
python scripts/build_site.py
```

### GitHub Pages Build & CI (`.github/workflows/pages.yml`)
1. `scripts/build_site.py` copies an explicit allowlist of public files into `_site/` (currently **~75 MB**, strictly guarded under **100 MB** by `tests/test_build_site.py`).
2. Every `assets/*.js` and `assets/*.css` URL is stamped with `?v=<8-char git SHA>`.
3. Links to `mujam_mawadi_alquran/muallim-tajwid.pdf` (140 MB) are rewritten to GitHub raw URLs.
4. The build aborts immediately on any Git LFS pointer file or any broken local link.
5. In CI:
   - The `test` job installs pinned `requirements-dev.txt`, pulls LFS assets (excluding the 140 MB scan), runs `pre-commit run --all-files`, runs `scripts/rebuild_all.py --check`, and runs `pytest -q` with Playwright Chromium.
   - The `deploy` job (`needs: test`, `main` only) verifies `data/quran_topics.db` starts with `SQLite format 3`, builds `_site/`, and uploads `github-pages-${{ github.run_attempt }}` so failed deploys can be safely re-run.
