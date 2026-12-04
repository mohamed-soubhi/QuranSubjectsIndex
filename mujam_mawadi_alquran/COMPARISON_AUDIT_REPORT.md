# Comparative Audit & Errata Report: `معجم مواضيع القرآن الكريم`

> **Source Book:** *معجم مواضيع القرآن الكريم* — إعداد: **محمد فايز كامل**، إشراف وتقديم: **الدكتور علي أبو الخير** (`muallim-tajwid معجم مواضيع القرأن.pdf`, 32 scanned pages)  
> **Extractions Audited:** `AGY-extract/mujam_mawadi_alquran.json` vs. `CLAUDE-extract/quran_topics.json` (+ `review_list.csv`)  
> **Canonical Validation Standard:** Kufic count, `riwayah: hafs_an_asim` (**114 Surahs**, **6,236 Ayahs**)  
> **Audit Branch:** `feat/mujam-mawadi-audit` &bull; **Date:** 2026-12-03

---

## 1. Executive Summary & Verdict

| Metric | `AGY-extract` | `CLAUDE-extract` | Winner / Assessment |
| :--- | ---: | ---: | :--- |
| **Chapters (`أبواب`)** | 14 | 14 | Tie (both capture all 14 chapters) |
| **Total Structural & Topic Nodes** | 501 topics | 868 nodes (744 citing + 124 containers, **0 empty leaves**) | **CLAUDE** — preserves atomic book hierarchy; AGY collapsed ~225+ topics into 5 mega-topics |
| **Citation Entries (Raw)** | 10,365 (9,685 single + 680 ranges) | 10,572 (9,802 single + 770 ranges) | **CLAUDE** (+207 citation entries, +90 ranges) |
| **Valid Citations (Hafs Kufic)** | 10,190 (**98.31%**) | 10,526 (**99.56%**) | **CLAUDE** (almost 4× fewer invalid citations) |
| **Invalid Citations (OOB / Zero)** | **175** (175 OOB, 0 zero) | **46** (43 OOB, 3 zero) | **CLAUDE** (and all 46 are self-flagged in `review_list.csv`) |
| **Expanded Valid Ayah Instances** | 16,633 | 17,639 | **CLAUDE** (+1,006 valid Ayah instances) |
| **Unique Canonical Ayahs Covered** | 5,987 / 6,236 (**96.01%**) | **6,181 / 6,236 (99.12%)** | **CLAUDE** (+194 more unique Ayahs covered) |
| **Unique Surahs Covered** | 114 / 114 (100%) | 114 / 114 (100%) | Tie |
| **In-Topic Duplicate Citations** | 1 | 4 | Minor in both (easy automated cleanup) |
| **Page / Column Provenance** | Chapter-level page list only | Exact `page`, `column`, `parent`, `path`, `refs_printed` | **CLAUDE** |
| **Front-Matter Accuracy (p. 2)** | Misread supervisor as `"الركن معالي أبو الخير"`, truncated intro | Exact verbatim `"الدكتور علي أبو الخير"` + all 11 points & closing Ayahs | **CLAUDE** |
| **Marqoom Schema Compliance** | Uses string `"Surah/Ayah"` & `"total_verse_references"` <!-- terminology: ignore --> | Uses `"sura"` instead of `"surah_number"` <!-- terminology: ignore --> | Both need Marqoom normalization before publishing |

### Bottom-Line Recommendation
**Use `CLAUDE-extract` as the sole golden baseline** and **do not merge citations blindly from `AGY-extract`**. Direct visual inspection of the scanned PDF pages (`pages 2, 7, 10, 16, 19, 20, 23, 28, 29, 30, 32`) proved that `AGY-extract` suffers from three severe, non-local corruption modes—**collapsing ~225+ atomic topics**, **hallucinating citations from LLM memory** (e.g., inflating page 7's `٢٠ ـ الوعد والوعيد` from 69 printed citations to 323), and **swapping RTL/LTR columns on page 29**. Conversely, `CLAUDE-extract` is structurally faithful, self-audits its anomalies via `review_list.csv` (50 topics / 80 issues), and its remaining ~12 OCR/parser defects are localized and cleanly repairable against the PDF.

---

## 2. What Is Common Between Both Extractions

1. **Top-Level Architecture:** Both capture the exact same **14 Chapters (`الباب الأول` through `الباب الرابع عشر`)** across pages 3–32, and both achieve **114 / 114 Surah coverage (100%)** once AGY's parenthesized range format (`Surah/(from-to)`) is parsed.
2. **Global Canonical Ayah Overlap:**
   - **Common unique Ayahs:** **5,970** (out of **6,198** union = **96.32% global Ayah Jaccard similarity**).
   - **AGY-only unique Ayahs:** only **17** (several stem from hallucinations/mis-parses rather than genuine misses by CLAUDE).
   - **CLAUDE-only unique Ayahs:** **211** (reflecting AGY's collapsed mega-topics and dropped ranges).
3. **Matched Topic-Level Agreement:**
   - **466 topic pairs** matched within the same chapter (**266** exact normalized title matches + **200** fuzzy/Ayah-overlap matches).
   - **244 / 466 matched topics (52.4%)** have **100% identical expanded Ayah sets**.
   - Across all 466 matched pairs: **11,430** common Ayah mappings, **3,809** AGY-only, **4,598** CLAUDE-only (dominated by Page 28–29 column swap and Page 7 hallucination).
4. **Authentic Large Narrative Ranges (Chapter 14):** Both extractions agree closely on the authentic multi-Ayah narrative ranges in `تذكيره صلى الله عليه وسلم بقصص الأقوام السابقة` (e.g., `7:59–156`, `11:25–102`, `12:3–103`, `18:60–102`, `20:9–99`, `21:51–91`, `26:10–68`, `26:104–192`, `27:7–59`, `28:3–56`), all verified directly on PDF page 30.
5. **16 Shared Invalid References:** Both extractions independently produced **16 identical out-of-bounds references**—providing a high-confidence fingerprint of **genuine printed-book misprints** in `muallim-tajwid معجم مواضيع القرأن.pdf` (detailed in §4.1).

---

## 3. Detailed Differences Between `AGY-extract` and `CLAUDE-extract`

### 3.1 Chapter-by-Chapter Breakdown

| Ch # | Chapter Title | AGY Topics | AGY Refs | CLAUDE Citing Topics | CLAUDE Refs | CLAUDE Pages | Primary Cause of Gap |
| :---: | :--- | ---: | ---: | ---: | ---: | :---: | :--- |
| 1 | الباب الأول: أركان الإسلام | 116 | 3,598 | **292** | 2,827 | 3–11 | AGY collapsed 80 `الصفات المضافة` + 96 `الصفات المفردة` into 2 mega-topics, duplicated `الجاهلون بالدين`, and hallucinated extra refs on p. 7 |
| 2 | الباب الثاني: الإيمان | 96 | 1,987 | **138** | 2,475 | 11–17 | AGY collapsed 21 `أسماء الجنة` + 22 `أسماء النار` into 2 mega-topics and dropped/merged 55 subtopics |
| 3 | الباب الثالث: العلوم | 12 | 90 | 12 | 92 | 18 | Nearly identical (12 vs 12 topics) |
| 4 | الباب الرابع: العمل (أس الحياة) | 16 | 638 | **40** | 637 | 18–20 | AGY collapsed 6 `حركة المال` topics and merged/skipped `النكاح` & `الحرب والقتال` subtopics (p. 19) |
| 5 | الباب الخامس: الدعوة إلى الله | 10 | 186 | 10 | 185 | 20 | Nearly identical (10 vs 10 topics) |
| 6 | الباب السادس: الجهاد | 23 | 223 | 23 | 220 | 20–21 | Nearly identical (23 vs 23 topics) |
| 7 | الباب السابع: الإنسان والعلاقات الاجتماعية | 44 | 641 | 44 | 681 | 21–23 | Same topic count; CLAUDE captures +40 refs |
| 8 | الباب الثامن: العلاقات الأخلاقية | 37 | 515 | 37 | 627 | 23–24 | Same topic count; CLAUDE captures +112 refs |
| 9 | الباب التاسع: تنظيم العلاقات المالية | 12 | 200 | 13 | 252 | 24–25 | AGY missing `٤ ـ جحود الأغنياء` (p. 25) + 52 refs |
| 10 | الباب العاشر: العلاقات القضائية | 28 | 220 | 28 | 223 | 25–26 | Nearly identical (28 vs 28 topics) |
| 11 | الباب الحادي عشر: العلاقات السياسية | 6 | 35 | 6 | 36 | 26 | Nearly identical (6 vs 6 topics) |
| 12 | الباب الثاني عشر: القصص القرآني | 51 | 303 | 51 | 347 | 26–27 | Same topic count; AGY differs on 2 Musa subtopics (`أم موسى`, `قوم موسى` vs `السحرة`, `قارون`) |
| 13 | الباب الثالث عشر: الديانات السابقة | 22 | 225 | 22 | 225 | 27–28 | Identical counts (22 topics, 225 refs) |
| 14 | الباب الرابع عشر: تنوع الخطاب الإلهي | 28 | 1,504 | 28 | 1,745 | 28–32 | AGY swapped Page 29 columns between Topics 1 & 2 and missed ~241 refs |
| **Total** | **14 Chapters** | **501** | **10,365** | **744** | **10,572** | **3–32** | — |

### 3.2 Five Photographically Verified Failure Modes in `AGY-extract`

1. **Mega-Topic Collapse (~225+ Atomic Topics Lost):**
   - `الصفات المضافة` (80 separate topics on pp. 3–4) → merged into 1 topic with only 95 refs.
   - `الصفات المفردة` (96 separate topics on pp. 4–5) → merged into 1 topic with only 76 refs (fewer than 1 ref per divine name!).
   - `الجنة - أسماؤها` (21 topics on p. 16) → merged into 1 topic (44 refs).
   - `النار - أسماؤها` (22 topics on pp. 16–17) → merged into 1 topic (45 refs).
   - `حركة المال` (6 topics on p. 19) → merged into 1 topic (23 refs), alongside omitted subtopics under `النكاح` (p. 19).
2. **LLM Citation Hallucination (Verified on PDF Page 7):**
   - On PDF page 7 right column, `٢٠ ـ الوعد والوعيد` has **69 printed citations** ending at `98:6` (`CLAUDE`: 69 refs, exact match).
   - `AGY-extract` output **323 citations** (288 AGY-only!), inventing `2/25, 2/38, 2/39, 2/80–82` and Surahs `99–108` (`108/1`) that do not exist on page 7. This same confabulation pattern accounts for most of AGY's **159 AGY-only out-of-bounds Ayah errors** (e.g., `32/31`, `11/125`, `50/54`, `13/106`, `67/68`, `74/79`, `84/37`).
3. **RTL/LTR Column Swap & Range Misattachment (Verified on PDF Pages 28–29):**
   - On PDF page 29, the right column continues Topic 1 (`١ ـ خطاب النبي ﷺ`, ending at `114:1–6`) and starts Topic 2 (`٢ ـ بيان أحوال الناس`) at the bottom, which then continues across the left column.
   - `AGY-extract` swapped page 29's left and right columns, assigning left-column Topic 2 ranges (`55:29–78`, `77:1–50`) into Topic 1 and right-column Topic 1 ranges (`37:73–149`) into Topic 2 (~947 AGY-only / 989 CLAUDE-only mismatch on Topic 1 alone!).
   - Similarly, on page 29 left column line 8, `(١٠٢ - ١١٠) ـ ١٩ / (٦٦ - ٧٦)` (RTL: `18:102–110`, then `19:66–76`) was read LTR by AGY as `19/(102-110)` (impossible, since Surah 19 has 98 Ayahs).
4. **Duplicated Subsection:** In Chapter 1 (`الفصل الأول: التوحيد`), AGY duplicated `الجاهلون بالدين` (`الإعراض عنهم`, `قبول توبتهم`) as both `ثانياً` and `تاسعاً`.
5. **Front-Matter Misread (Verified on PDF Page 2):** AGY misread the red calligraphic title `الدكتور علي أبو الخير` as `"الركن معالي أبو الخير"` and truncated the introduction's methodology points and closing Ayahs.

---

## 4. Complete Errata Registry (Quran Standard Audit)

### 4.1 Confirmed & High-Confidence Printed-Book Misprints (16 Shared by Both + 10 CLAUDE-Flagged Confirmed on PDF)

Every row marked **PDF Confirmed** was visually verified on the rendered scan of `muallim-tajwid معجم مواضيع القرأن.pdf`.

| Page (Col) | Topic (`CLAUDE`) | Printed Citation | Surah Max Ayah | In AGY Too? | Verification Status | Likely Intended Reference / Notes |
| :---: | :--- | :---: | :---: | :---: | :--- | :--- |
| p. 7 (right) | `٢٠ ـ الوعد والوعيد` | `15:106` | 99 | No | **PDF Confirmed** | Literally printed `١٥ / ١٠٦` (Al-Hijr has 99 Ayahs) |
| p. 7 (left) | `٣ ـ تنزيهه تعالى عن الشرك` | `72:50` | 28 | No | **PDF Confirmed** | Literally printed `٧٢ / ٥٠ و ٣` (Al-Jinn has 28 Ayahs) |
| p. 9 (right) | `١ ـ الدين عند الله` | `72:84` | 28 | **Yes** (under `تأييد رسالته`) | Shared Invalid | Al-Jinn has 28 Ayahs; check PDF p. 9 |
| p. 10 (left) | `و ـ سجدات التلاوة` | `52:62` | 49 | No | **PDF Confirmed** | Printed `٥٢ / ٦٢`; clearly meant **`53:62`** (An-Najm Sajdah!) |
| p. 15 (left) | `أ ـ فرزهم لفئات` | `90:70` | 20 | **Yes** | Shared Invalid | Al-Balad has 20 Ayahs; check PDF p. 15 |
| p. 16 (right) | `أ ـ صفاتها والتعريف بها` | `76:38` | 31 | **Yes** | **PDF Confirmed** | Literally printed `٧٦ / ٥ و ٣٨` (Al-Insan has 31 Ayahs) |
| p. 16 (right) | `ب ـ أصحابها ومنازلهم` | `42:69`, `42:73` | 53 | No | **PDF Confirmed** | Literally printed `٤٢ / ٧ و ٢٢ و ٤٣ و ٦٩ و ٧٣`; likely meant **`43:69, 73`** (Az-Zukhruf!) |
| p. 16 (right) | `ب ـ أصحابها ومنازلهم` | `76:38` | 31 | **Yes** | **PDF Confirmed** | Literally printed `٧٦ / ٥ و ٣٨` (repeated misprint) |
| p. 16 (left) | `٢١ ـ يمين` | `57:38`, `57:90`, `57:91` | 29 | **Yes** (all 3) | **PDF Confirmed** | Literally printed `٥٧ / ٢٧ و ٣٨ و ٩٠ و ٩١`; clearly meant **`56:27, 38, 90, 91`** (Al-Waqi'ah — *أصحاب اليمين*!) |
| p. 17 (right) | `١٤ ـ السعير` | `14:55` | 52 | **Yes** | Shared Invalid | Ibrahim has 52 Ayahs; check PDF p. 17 |
| p. 17 (left) | `أ ـ سلوكه ووظيفته` (الشيطان) | `59:107` | 24 | **Yes** | Shared Invalid | Al-Hashr has 24 Ayahs; check PDF p. 17 |
| p. 19 (right) | `٣ ـ الربا` | `2:289` | 286 | **Yes** | **PDF Confirmed** | Literally printed `٢ / ٢٧٥ و ٢٨٩`; likely meant **`2:278` or `2:279`** |
| p. 19 (left) | `١ ـ القتال في المسجد الحرام...` | `2:291` | 286 | No | **PDF Confirmed** | Literally printed `٢ / ٢٩١ و ١٩٤ و ٢١٧`; clearly meant **`2:191`** |
| p. 20 (right) | `أ ـ ضرورة هديوية على المؤهلين للدعوة` | `97:9` | 5 | **Yes** | **PDF Confirmed** | Literally printed `٩٧ / ٩`; likely meant **`87:9`** (*فذكر إن نفعت الذكرى*) |
| p. 21 (right) | `١ ـ قوانين وحدود حربية` | `8:87` | 75 | **Yes** | Shared Invalid | Al-Anfal has 75 Ayahs; check PDF p. 21 |
| p. 23 (right) | `٤ ـ الحكمة` | `5:129, 151, 231, 251, 269` | 120 | **Yes** (`5:129`) | **PDF Confirmed** | Literally printed `٥ / ١٢٩ و ١٥١ و ٢٣١ و ٢٥١ و ٢٦٩`; clearly meant **Surah `2` Al-Baqarah** (`2:129, 151, 231, 251, 269` — the 5 Hikmah Ayahs!) |
| p. 24 (left) | `١٠ ـ الرياء` | `2:364` | 286 | **Yes** | Shared Invalid | Likely printed typo for **`2:264`** (*كالذي ينفق ماله رئاء الناس*!) |
| p. 25 (left) | `١ ـ القصاص والجزاء` | `16:216` | 128 | **Yes** | Shared Invalid | Likely printed typo for **`16:126`** (*وإن عاقبتم فعاقبوا بمثل...*!) |
| p. 26 (right) | `د ـ الحكم` | `35:154` | 45 | **Yes** | Shared Invalid | Fatir has 45 Ayahs; check PDF p. 26 |
| p. 26 (left) | `أ ـ قومه` (نوح) | `36:105` | 83 | **Yes** | Shared Invalid | Likely printed typo for **`26:105`** (*كذبت قوم نوح المرسلين*!) |
| p. 28 (right) | `ب ـ جرأتهم على الله ونقض العهد` | `90:30`, `90:31` | 20 | No | **PDF Confirmed** | Literally printed `٩٠ / ٣٠ و ٣١`; clearly meant **`9:30, 31`** (At-Tawbah!) |

### 4.2 CLAUDE-Only Invalid References (Parser/OCR Bugs & Pending PDF Checks)

| Page (Col) | Topic (`CLAUDE`) | Invalid Ref(s) | Root Cause / Action |
| :---: | :--- | :--- | :--- |
| p. 30 (right/left) | `٦ ـ خطاب قومه ﷺ` (`t0843`) | `71:73–90`, `71:102–110`, `71:113`, `71:114`, `71:125–129` | **Confirmed CLAUDE Parser Bug (PDF p. 30):** Book prints `٩ / ... و (٤٢ - ٧١) و (٧٣ - ٩٠)...` — parser mistook `71` at end of range `(42-71)` as Surah 71! **Fix:** reassign all 5 ranges/ayahs back to **Surah 9 (At-Tawbah)** (all valid, max 129). |
| p. 30 (right/left) | `٦ ـ خطاب قومه ﷺ` (`t0843`) | `39:0` (×2), `39:79–85`, unclear range `[175, 79]` in Surah 7 | **CLAUDE OCR Bug (PDF p. 30):** `7:(175-179)` mis-OCR'd as `[175, 79]`; `39:79–85` & `39:0` need 1-line check on p. 30 left column (`41:(79-85)`? Verify `39` vs `40` on p. 30). |
| p. 32 (left) | `٦ ـ خطابه تعالى لعباده` (`t0868`) | `43:8555` | **Confirmed CLAUDE OCR Bug (PDF p. 32):** Book prints `٢٩ / ٥٦ ـ ٤٣ / ٦٨` followed by decorative `* * * * *` ornament. **Fix:** replace `43:8555` with **`43:68`**. |
| p. 28–29 (right) | `١ ـ خطاب النبي ﷺ` (`t0838`) | `75:676` | **Confirmed CLAUDE OCR Merge (PDF p. 29 right):** Merged digits across `٧٥` / `٧٦` separator. **Fix:** inspect p. 29 right col line 17 and split into exact `75:...` and `76:...` citations. |
| p. 17 (left) | `د ـ الفؤاد` (`t0468`) | `28:0` | **CLAUDE OCR Bug:** Misread `١٠` (`28:10` — *وأصبح فؤاد أم موسى فارغاً*!) as `0`. **Fix:** verify on PDF p. 17 and change to `28:10`. |
| p. 3 (right) | `٢ ـ وحدانيته تعالى` (`t0005`) | `65:23` | Verify on PDF p. 3 (likely `65:12` or `59:23` or `25:2` misread/misprint). |
| p. 8 (right) | `٤ ـ افتراؤهم على الله...` (`t0227`) | `6:183` | Verify on PDF p. 8 (Al-An'am max 165; check if printed `6:183` or `7:183`). |
| p. 9 (right) | `١ ـ صفاتهم` (`t0248`) | `68:55` | Verify on PDF p. 9 (Al-Qalam max 52; check printed digit). |
| p. 18 (right) | `٢ ـ الحث على التفكر والتعقل` (`t0481`) | `20:138` | Verify on PDF p. 18 (Taha max 135; check `20:128`). |
| p. 21 (left) | `٣ ـ الرجل والمرأة` (`t0599`) | `57:39` | Verify on PDF p. 21 (Al-Hadid max 29; check Surah `53:39` or `53:45`). |
| p. 27 (left) | `١ ـ مواقفهم مع موسى...` (`t0816`) | `87:110` | Verify on PDF p. 27 (Al-A'la max 19; check `7:110`!). |

### 4.3 CLAUDE Review Queue — Unparsed / Missing-Surah / Unreadable-Mark Items (18 Topics in `review_list.csv`)

In addition to the 46 invalid references, `CLAUDE-extract/review_list.csv` proactively flags **18 topics** where the OCR/parser dropped a Surah number or hit a blurred scan mark (0 invalid refs emitted, but potentially missing valid citations):
- **Pages 3–5 (Divine Attributes & Names — 12 topics):** `t0004` (merged Surah `3944` → clearly `39:44`!), `t0013` (Ayah `6` missing Surah + unreadable mark), `t0031`, `t0049`, `t0059`, `t0067`, `t0075`, `t0079`, `t0084`, `t0092`, `t0098`, `t0115`, `t0156`.
- **Page 6 (`t0201 أ ـ حمده وتسبيحه تعالى`):** Ayah `3` missing Surah, invalid Surah `119` (likely `110:3` or `17:44` merged).
- **Page 11 (`t0308 ١ ـ فرضية الحج وآدابه`):** Ayahs `158, 189, 196, 200, 203` missing Surah → **all 5 are famous Hajj Ayahs in Surah `2` (Al-Baqarah: 158, 189, 196, 200, 203)!** Only the leading `٢ /` was missed by OCR!
- **Page 18 (`t0492 ٢ ـ الفلك`, `t0495 ١ ـ الثبات على المبدأ`):** merged Surah `1716` (`17:66`? check PDF p. 18), Ayah `146` missing Surah (likely `3:146`!).
- **Page 24 (`t0687 ١ ـ وظيفة المال وفتنته`):** Ayahs `155, 188, 279` missing Surah → **all 3 are in Surah `2` (Al-Baqarah: 155, 188, 279)!**
- **Page 27 (`t0794 ٢٤ ـ قارون`):** Ayahs `76, 83` missing Surah → **both are in Surah `28` (Al-Qasas: 76, 83)!**
- **Page 29 (`t0839 ٢ ـ بيان أحوال الناس`):** `unclear range [8, 0, 1]` in Surah 74.

### 4.4 In-Topic Duplicate Citations
- **`CLAUDE-extract` (4 duplicates):** `p.14 د ـ ملائكة الرحمة (13:24)`, `p.14 أ ـ بيان حقيقته وارتباطه بالكتب السابقة (26:2)`, `p.21 ٢ ـ تكريمه وإنعام الله عليه (16:4)`, `p.30 ٦ ـ خطاب قومه ﷺ (39:0)`.
- **`AGY-extract` (1 duplicate):** `Ch.14 بيان أحوال الناس... (33/29)`.

### 4.5 Summary of `AGY-extract` Out-of-Bounds Errors (175 Total)
- **16** are shared printed-book misprints (§4.1).
- **159** are **AGY-only out-of-bounds errors**, concentrated in Chapter 2 (**66**), Chapter 14 (**32**), Chapter 1 (**29**), and Chapter 7 (**15**), driven by LLM memory confabulation and RTL range-boundary errors.

---

## 5. Recommended Action Plan

1. **Adopt `CLAUDE-extract` as the Official Extraction Baseline** for *معجم مواضيع القرآن الكريم* (32 pages), and archive `AGY-extract` as a benchmark reference only (just as `gemini-extract` was archived alongside `claude-extraction` for Book 1).
2. **Phase A — Deterministic Cleanup of CLAUDE OCR/Parser Bugs (~25 targeted fixes against PDF):**
   - Fix the 5 confirmed high-impact OCR/parser bugs (`p.30` Surah `71` → `9`, `p.32` `43:8555` → `43:68`, `p.29` `75:676`, `p.17` `28:0` → `28:10`, `p.3` `3944` → `39:44`).
   - Restore the missed leading Surah numbers on pages 11 (`2:158, 189, 196, 200, 203`), 18 (`3:146`), 24 (`2:155, 188, 279`), and 27 (`28:76, 83`) after 1-minute PDF spot verification.
   - Visually verify the remaining ~12 unreadable marks on pages 3–5 and ~6 single-ref OOB candidates (`p.3, 8, 9, 18, 21, 27`) directly on rendered PDF scans.
   - Deduplicate the 4 in-topic duplicate citations.
3. **Phase B — Document Genuine Printed-Book Misprints Faithfully (Following Project Policy):**
   - Keep the ~22 confirmed printed-book misprints (e.g., `2:289`, `2:291`, `5:129–269`, `52:62`, `57:38/90/91`, `76:38`, `90:30–31`, `97:9`) documented in `confirmed_source_misprints` metadata with `is_erratum: true` and scholarly notes (matching how `77:78` is handled in Book 1) rather than silently altering the historical printed source.
4. **Phase C — Convert to Marqoom Standard Schema & Integrate (Optional v3.0 / Multi-Book Expansion):**
   - Rename `"sura"` → `"surah_number"` <!-- terminology: ignore -->, add `"riwayah": "hafs_an_asim"`, validate with `pre-commit` (`quranic-data` + `quranic-terminology`), and decide whether to publish *معجم مواضيع القرآن الكريم* as a **second dataset/book source** alongside Book 1 (potentially raising combined Quranic Ayah coverage from **88.74%** to **>99.4%**!).

---

## 6. Phase A Human-in-the-Loop Sign-Off & Accuracy Showcase (Completed 2026-12-04)

All **53 flagged topics** across **26 scanned PDF pages** were visually reviewed by the project maintainer via [PHASE_A_REVIEW_LOOP.html](PHASE_A_REVIEW_LOOP.html) (decisions logged in [phase_a_decisions.json](phase_a_decisions.json)):
- **12 OCR/parser defect topics** fixed faithfully to match the printed PDF (including a **full line-by-line audit of page 30** for `t0843`, which additionally uncovered 3 silent OCR/parser bugs: `8:5–59` → `8:55–59`, `13:14–43` shifted into Surah 19, and `28:51–75` merged into Surah 27; plus confirming `76:23–26` & `74:27` on `t0838`).
- **30 printed-book errata topics** (27 OOB/nonexistent-Surah misprints + 2 printed duplicates + the printed range typo `3:76–180` for `3:176–180` on p. 30, plus the printed title typo `"ضرورة هديوية"` on `t0546` and the scholarly note `15:50` on `t0211` and `90:17–20` on `t0405`) preserved **verbatim as printed** with structured errata notations in [ERRATA_REPORT.md](ERRATA_REPORT.md) and [ERRATA_REPORT.html](ERRATA_REPORT.html).
- **12 false-alarm topics** (pp. 3–5) verified 100% clean on the scans.

### Featured Visual Evidence for Accuracy Reporting
1. **`t0201` (p. 6 left — `أ ـ حمده وتسبيحه تعالى`):** Book literally prints `١١٩ / ٣` (nonexistent Surah 119) — intended **`110:3`** (An-Nasr).  
   ![t0201 Visual Audit Evidence](../screenshots/Screenshot%202026-12-04%20012756.png)
2. **`t0288` (p. 10–11 — `و ـ سجدات التلاوة`):** Book literally prints `٥٢ / ٦٢` split across page 10 bottom and page 11 top (At-Tur has 49 Ayahs) — intended **`53:62`** (An-Najm Sajdah).  
   ![t0288 Visual Audit Evidence](../screenshots/Screenshot%202026-12-04%20014328.png)
3. **`t0599` (p. 21–22 — `٣ ـ الرجل والمرأة`):** Book literally prints `٥٧ / ٣٩` right between Surah 70 and Surah 76 (Al-Hadid has 29 Ayahs) — digit transposition for **`75:39`** (Al-Qiyamah).  
   ![t0599 Visual Audit Evidence](../screenshots/Screenshot%202026-12-04%20020706.png)
