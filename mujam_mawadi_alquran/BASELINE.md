# Official Extraction Baseline & Scholarly Editorial Policy: `معجم مواضيع القرآن الكريم`

> **Status:** Step 1 Adopted (`feat/mujam-mawadi-audit`, 2026-12-03)  
> **Source Book:** *معجم مواضيع القرآن الكريم* — إعداد: **محمد فايز كامل**، إشراف وتقديم: **الدكتور علي أبو الخير** (`muallim-tajwid معجم مواضيع القرأن.pdf`, 32 scanned pages)  
> **Canonical Quran Standard:** Kufic count, `riwayah: hafs_an_asim` (**114 Surahs**, **6,236 Ayahs**)

---

## 1. Baseline Designation (Step 1)

Following the comparative audit ([COMPARISON_AUDIT_REPORT.md](COMPARISON_AUDIT_REPORT.md) / [COMPARISON_AUDIT_REPORT.html](COMPARISON_AUDIT_REPORT.html)):

| Role | Path | Status & Usage |
| :--- | :--- | :--- |
| **Official Extraction Baseline** | `CLAUDE-extract/quran_topics.json` (+ `.md`, `.html`, `review_list.csv`) | **Golden Baseline (Immutable Raw Snapshot).** 14 chapters, 868 nodes (744 citing topics, 0 empty leaves), 10,572 citation entries (99.56% valid), 6,181 / 6,236 unique Ayahs (99.12%), full page/column provenance. |
| **Benchmark Archive Only** | `AGY-extract/mujam_mawadi_alquran.json` (+ `.md`, `.html`) | **Archived Reference Only — Do Not Merge.** Retained for comparative benchmarking only (analogous to `gemini-extract/` for Book 1). |
| **Source Scan (Ground Truth)** | `muallim-tajwid معجم مواضيع القرأن.pdf` | Primary photographic ground truth for all Phase A & Phase B verification. |

---

## 2. Scholarly Integrity Policy (Preserving Book Text + Explicit Notation)

All downstream curation (Phase A, Phase B, Phase C) MUST strictly enforce the project's editorial policy:

1. **Preserve the Printed Book Text Verbatim:**
   - Topic titles, structural hierarchy, and printed citation strings (`refs_printed`) remain faithful to the original printed book — **never silently alter the historical author's text or printed misprints**.
2. **Separate Extraction/OCR Fixes from Printed-Book Errata:**
   - **Category A — OCR / Parser Defects (Faithful-to-Book Fixes):** Where the printed PDF clearly shows a valid or specific citation (e.g. `43/68` mis-OCR'd as `43:8555`, or a dropped leading Surah number `٢ /` on p. 11), the digital extraction is corrected to match the **actual printed page**, and every fix is recorded transparently in a structured `extraction_fixes` notation log with PDF page, column, before/after values, and reviewer approval.
   - **Category B — Confirmed Printed-Book Misprints (Errata Notation Only):** Where the scanned PDF literally prints an out-of-bounds or erroneous reference (e.g., `52/62` for `53:62`, `5/129, 151, 231, 251, 269` for Surah `2`, `90/30, 31` for `9:30, 31`), the printed citation stays preserved as-is (`is_erratum: true`), paired with structured `errata_notes` documenting the literal printed text, canonical validation reason, and scholarly suggested reference (consistent with `confirmed_source_misprints` in Book 1).
   - **Category C — In-Topic Duplicates & Unreadable Marks:** Verified photographically against the PDF; if printed twice in the book, kept faithfully with notation; if an OCR/parser artifact, fixed with notation.
3. **Human-in-the-Loop Sign-Off (Phase A):**
   - No Phase A fix or erratum annotation is committed to the curated dataset until reviewed and approved by the project maintainer via the visual review packet (`PHASE_A_REVIEW_LOOP.html`).

---

## 3. Audit Scope for Phase A

- **53 unique flagged topics** across **26 scanned PDF pages** (`pages 3–11, 14–21, 23–30, 32`), covering:
  - All **50 topics** (80 issues) from `CLAUDE-extract/review_list.csv`
  - All **46 invalid citations** (43 out-of-bounds + 3 zero-Ayah)
  - All **4 in-topic duplicate citations**
- Every single one of the 53 topics is visually checked against high-resolution scans of `muallim-tajwid معجم مواضيع القرأن.pdf` and presented with cropped PDF evidence in `PHASE_A_REVIEW_LOOP.html`.
