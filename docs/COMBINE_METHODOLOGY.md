# منهجية الدمج — Combine Methodology for the Combined Index (الفهرس المجمع)

> **Status:** Approved by the owner, 7 Dec 2026. This is the **binding rulebook** for Phase 7 (stages 7a v2 → 7e). The project plan is in [`COMBINED_INDEX_PLAN.md`](COMBINED_INDEX_PLAN.md); this file defines *how* topics from the two books are compared, related, merged and reviewed.
> **Applies to:** Book 1 «فهرس مواضيع القرآن الكريم» (`book_1`) and Book 2 «معجم مواضيع القرآن الكريم» (`book_2`), and any later book added with the `add-index-book` skill.
> **Evidence base:** the Stage 7a v1 candidates report (`reports/combined_index_candidates.json`, PR #11), checked in Review 3 (§9).

---

## خلاصة المنهجية (بالعربية)

**الهدف:** بناء «الفهرس المجمع» من الكتابين دون تعديل أيٍّ منهما، بحيث يُدمج الموضوع المكرر في موضوع واحد، ويُربط ما سواه بعلاقات واضحة، ويُوثَّق كل قرار بشري.

1. **لا يُعدَّل الأصل:** الكتابان يبقيان كما طُبعا؛ والفهرس المجمع طبقة مشتقة تحفظ لكل موضوع مصدره (الكتاب، العنوان المطبوع، الصفحة، العمود، الموضع في الشجرة).
2. **أربع علاقات بدل «دمج أو لا»** (على معيار SKOS المعتمد لربط المكانز):
   - **تطابق تام `exactMatch`** — الموضوع نفسه ← **يُدمج**: اتحاد الآيات، عنوان واحد، ويُحفظ العنوان الآخر عنواناً بديلاً قابلاً للبحث.
   - **أعم / أخص `broadMatch` / `narrowMatch`** — أحدهما جزء من الآخر ← **لا يُدمج**، بل يوضع فرعاً تحته.
   - **ذو صلة `relatedMatch`** — موضوعان متقاربان ← رابط «انظر أيضاً» فقط.
   - **مشترك لفظي (لا علاقة)** — اللفظ واحد والمعنى مختلف (مثل «الرحمة» خُلقاً و«الرحمة» حقاً على وليّ الأمر) ← يبقيان منفصلين، ويُميَّز العنوان بموضعه.
3. **الدمج لا يتسلسل:** مجموعة التطابق التام تضم **موضوعاً واحداً على الأكثر من كل كتاب**، إلا بموافقة صريحة من المراجع؛ فلا تُدمج موضوعات متباينة عبر موضوع ثالث واسع.
4. **دليلان لا دليل واحد:** لا يُقترح دمج إلا بتوافق **العنوان والآيات معاً**، مع **اتفاق الموضع** (الباب ↔ الموضوع الرئيس).
5. **الآية الواحدة دليل ضعيف:** الموضوع الذي له آيتان أو أقل لا يُدمج إلا بتطابق العنوان؛ فالآية الواحدة قد تجمع عدة أسماء أو معانٍ (مثل آل عمران ٢٦: «مالك الملك» و«المذلّ»).
6. **الموضوع الواسع لا يبتلع الصغير:** إذا كان أحدهما أكبر من الآخر بأكثر من خمسة أضعاف فالعلاقة «أعم/أخص» لا «تطابق».
7. **قوائم الأسماء** (الأسماء الحسنى، أسماء الأنبياء والأعلام، أسماء الجنة والنار ونحوها) تُطابَق **بالاسم وحده**، ولا تُطابَق باشتراك الآيات أبداً.
8. **الشجرة:** الموضوعات الرئيسة الخمسة عشر في الكتاب الأول هي الأساس، ويُلحق بها أبواب الكتاب الثاني؛ وما لا مقابل له («تنوع الخطاب الإلهي») يصبح عنواناً رئيساً جديداً.
9. **المراجعة بحسب الخطورة:** إقرار جماعي للفئة الآمنة فقط مع تدقيق عيّنة عشوائية ١٠٪، وما عداها يُراجع واحداً واحداً بحسب الأبواب. **عند الشك يُفصل ولا يُدمج**؛ فالدمج الخاطئ أسوأ من الربط الناقص.
10. **لا يُنشر إلا ما رُوجع:** المرشحات الآلية ليست نتائج، ولا تُعرض أرقامها على أنها جودة أو اتفاق علمي.

---

## 1. Principles

1. **Source books are never edited.** The Combined Index is a derived layer. Every unified topic records each source topic it came from: `book_id`, `source_topic_id`, printed title, page, column and parent path.
2. **Relations, not a yes/no merge.** Every candidate pair ends with exactly one relation from §2.
3. **Union, never drop.** A merged topic's Ayahs are the union of its sources, and each Ayah keeps the list of books that cite it. An Ayah cited by one book only is not an error.
4. **Printed forms are kept.** Ranges and single citations stay as printed for each source. Ayah sets are expanded only to compare and count.
5. **Errata follow the source.** Citations marked as errata or invalid in a book are not counted as Ayahs; they keep their existing errata note.
6. **Conservative by default.** When the evidence is not clearly sufficient, the pair stays separate with a `relatedMatch` link, or with no relation. A missing merge can be added later; a wrong merge misleads every reader.
7. **Decisions are data.** Every relation that a person confirmed is stored in `data/combined_index_decisions.json` (§7). Rebuilds never re-decide.
8. **Every citing topic is accounted for.** Each of the 1,126 citing Book 1 topics and 744 citing Book 2 topics ends up merged, placed, linked, or standing alone, never silently lost.
9. **Marqoom terminology** in all code, field names and English text.

## 2. The Relations (SKOS)

The relation names follow [SKOS mapping properties](https://www.w3.org/TR/skos-reference/#mapping), the W3C standard for linking thesauri, so the output can be reused by other Quranic and library projects.

| Relation | Arabic | Meaning | Effect in the Combined Index |
| :-- | :-- | :-- | :-- |
| `exactMatch` | تطابق تام | The same topic in both books | **Merged** into one unified topic: Ayah union, one canonical title, the other title kept as a searchable alias (`altLabel`) |
| `broadMatch` | أعم | The Book 2 topic is **broader** than the Book 1 topic (the Book 1 topic is part of it) | Not merged; the narrower topic is placed under the broader one, or linked to it |
| `narrowMatch` | أخص | The Book 2 topic is **narrower** than the Book 1 topic | Not merged; placed under the broader topic, or linked to it |
| `relatedMatch` | ذو صلة | Related but distinct topics | A "see also" link (انظر أيضاً) only |
| `homonym` (no relation) | مشترك لفظي | Same or similar wording, different meaning or context | Kept separate; titles are disambiguated with their parent heading, e.g. «الرحمة (الأخلاق الحميدة)» and «الرحمة (حقوق الناس على ولي الأمر)» |
| `none` | لا علاقة | No meaningful relation | Each stays a single-book topic |

Direction convention: relations are written **from Book 2 to Book 1**. `narrowMatch` means "the Book 2 topic is narrower than the Book 1 topic". The decisions file stores the pair explicitly, so the direction is never ambiguous.

## 3. Evidence and Measures

Each pair (Book 1 topic `A`, Book 2 topic `B`) is described by these measures. All are computed from `topics` and `v_topic_ayahs` in `data/quran_topics.db`.

| Measure | Definition |
| :-- | :-- |
| **Normalized title** | Remove the numbering and outline prefixes («١ ـ», «(٣)-», «أ ـ», «أولاً:», «الباب …:»), cross-references («انظر …»), diacritics and tatweel; unify alef forms, ة/ه and ى/ي; drop the article ال except in «الله» and relative pronouns. |
| **Title match** | `exact`: equal normalized titles · `close`: token Jaccard or sequence ratio ≥ 0.75, or one title contains the other (≥ 4 letters) · `different`: otherwise |
| **Ayah sets** | Expanded Ayah sets `S(A)` and `S(B)`, keyed by (`surah_number`, `ayah_number`), with errata excluded |
| **Jaccard** | `J = |S(A) ∩ S(B)| / |S(A) ∪ S(B)|` |
| **Containment** | `C(A) = |∩| / |S(A)|` and `C(B) = |∩| / |S(B)|`, the share of each topic's Ayahs found in the other |
| **Size ratio** | `R = max(|S(A)|, |S(B)|) / min(|S(A)|, |S(B)|)` |
| **Shared** | `|S(A) ∩ S(B)|` |
| **Context** | `same`: `B`'s chapter (باب) is mapped (§5) to `A`'s main topic · `different`: otherwise |

**Size classes**
- **Small topic:** 2 Ayahs or fewer. Ayah overlap alone is never enough evidence.
- **Umbrella topic:** more than 100 Ayahs (30 in Book 1, 19 in Book 2). It can be the broader side of `broadMatch`/`narrowMatch`, but is merged only with another umbrella topic of the same title.

**Name lists (قوائم الأسماء).** A curated, owner-reviewed file, `data/combined_index_name_lists.json`, lists the topics that are *names* rather than themes:
- the divine names (الأسماء الحسنى): Book 2 «الصفات المفردة» (97) and «الصفات المضافة» (82), and the matching Book 1 topics under «التوحيد»;
- names of prophets and people: Book 2 «أسماء من جاء ذكرهم في القرآن» (57) and the prophets' stories;
- names of the Garden, the Fire and the Last Day: Book 2 «أسماؤها» (45), and the like.

## 4. Decision Rules

The rules are applied in this order. The first rule that matches assigns the **proposed** relation and the review tier (§6). A person always confirms the final relation.

| # | Condition | Proposed relation | Tier |
| :-- | :-- | :-- | :-- |
| N1 | Both topics in a name list, and **exact** title | `exactMatch` | A if both have ≥ 3 Ayahs and J ≥ 0.8, else B |
| N2 | Both topics in a name list, title **not exact** | `none` (never matched through shared Ayahs) | — |
| E1 | **Exact** title, **same** context, both ≥ 3 Ayahs, J ≥ 0.8 | `exactMatch` | **A** (bulk confirm) |
| E2 | **Exact** title, **same** context, J ≥ 0.5, or containment of the smaller topic ≥ 0.8 with R ≤ 5 | `exactMatch` (one book is more detailed) | B |
| E3 | **Exact** title, **same** context, small topic, shared ≥ 1 | `exactMatch` | B |
| H1 | **Exact** title, **different** context, J < 0.3 | `homonym` | B |
| H2 | **Exact** title, shared = 0 | `homonym` | B |
| X1 | **Exact** title, **same** context, J < 0.5 and containment < 0.8 | **Genuine conflict**: the reviewer decides `exactMatch` (with a note) or `homonym`, or `relatedMatch` | C |
| E4 | **Close** title, same context, J ≥ 0.5, both ≥ 3 Ayahs, R ≤ 5 | `exactMatch` with the other title as alias | B |
| B1 | Containment of the smaller topic ≥ 0.8, shared ≥ 2, R > 5 (any title) | `broadMatch` / `narrowMatch` | B |
| R1 | J ≥ 0.3, or containment of the smaller topic ≥ 0.5, with shared ≥ 2, same context | `relatedMatch` | B |
| R2 | **Different** title, J ≥ 0.5, but a small topic or R > 5 | `relatedMatch` (never `exactMatch`) | B |
| — | Anything else | `none` | — |

**Group rules (no chains)**
- **G1.** An `exactMatch` group holds **at most one topic from each book**. A larger group (a true one-to-many merge) needs a reviewer decision with action `approve_group`.
- **G2.** A topic belongs to **at most one** `exactMatch` group. If rules E1–E4 propose two partners for one topic, the higher-scoring pair stays `exactMatch` (score order: Jaccard, then title match, then shared Ayahs), and the others are demoted to `relatedMatch` for review.
- **G3.** `broadMatch`, `narrowMatch` and `relatedMatch` links are never followed transitively. They never pull topics into a merge.
- **G4.** Topics repeated inside one book (same title under different parents: 32 in Book 1, 16 in Book 2) are treated as **separate** topics. Each one is matched on its own context.

## 5. The Unified Tree

- **Backbone:** Book 1's 15 main topics (الموضوعات الرئيسة).
- **Chapter mapping:** each Book 2 chapter (باب) is mapped to the Book 1 main topic that covers the largest share of its Ayahs (*coverage*).
  - Coverage ≥ 0.85: mapped automatically, then confirmed by the reviewer.
  - Coverage 0.60–0.85 with a matching title (for example «الديانات السابقة» → «الديانات», 0.69): mapped after review.
  - Otherwise, the chapter becomes a **new main heading**.
- **Measured in 7a v1:**
  - 12 of the 14 chapters have coverage of 0.88–0.98.
  - «الباب الثالث عشر: الديانات السابقة» has 0.69 and maps to «الديانات» after review.
  - «الباب الرابع عشر: تنوع الخطاب الإلهي» has 0.59 with no matching title, so it **becomes a new main heading**.
- **Placement:**
  - a merged topic sits where its Book 1 source sits;
  - a Book 2-only topic sits under its mapped main heading, following its own parent chain;
  - a `narrowMatch` topic sits under its broader partner.

## 6. Review Protocol

| Tier | What | How it is reviewed |
| :-- | :-- | :-- |
| **A** | E1 and N1 (exact title, same context, ≥ 3 Ayahs, J ≥ 0.8) | **Bulk confirmation by chapter.** Before confirming, a **random 10% sample** (fixed seed, recorded in the decisions file) is checked one by one. If more than **2%** of the sample is wrong, the whole tier is reviewed one by one. |
| **B** | All other proposed relations | One by one, in batches by chapter. The review page shows both topics side by side: title, path, page link, the Ayahs with the shared ones highlighted, and the measures. |
| **C** | Genuine conflicts (X1) | One by one by the owner, with a written outcome for each. The owner may flag any decision for later scholarly review (§7, `scholar_review`). |

- **Reviewer:** the owner reviews every tier, including tier C and the name lists. Any decision can carry a `scholar_review` annotation, so a scholar can check it later without blocking the build.
- **Every decision is recorded:** the relation, the canonical title and aliases (for merges), the placement, and a note.
- **When in doubt:** choose `relatedMatch` or `none`, never `exactMatch`.
- **Canonical title of a merged topic:** the clearer and more complete title, with the other kept as an alias. A tie goes to Book 1's wording, which is the backbone.

## 7. Decisions File

`data/combined_index_decisions.json` is reviewed, committed, and validated by a test:

```json
{
  "schema": "quranic-combined-index-decisions-v1",
  "methodology": "docs/COMBINE_METHODOLOGY.md",
  "sample_seed": 20261207,
  "chapter_mapping": [
    {"book2_bab": "الباب الأول: أركان الإسلام", "major_topic": "أركان الإسلام", "coverage": 0.9761, "decision": "confirmed"}
  ],
  "decisions": [
    {
      "decision_id": "d0001",
      "relation": "exactMatch",
      "action": "confirm",
      "tier": "A",
      "rule": "E1",
      "source_topics": [
        {"book_id": "book_1", "source_topic_id": "…", "source_hash": "…"},
        {"book_id": "book_2", "source_topic_id": "t0123", "source_hash": "…"}
      ],
      "unified_title": "الاستغفار",
      "aliases": ["أ ـ الاستغفار"],
      "parent": "الإيمان",
      "evidence": {"jaccard": 1.0, "containment_b1": 1.0, "containment_b2": 1.0, "shared_ayahs": 22, "title_match": "exact", "context": "same"},
      "note": "",
      "scholar_review": {"requested": false, "question": "", "status": "none", "scholar_note": ""},
      "reviewed_by": "owner",
      "reviewed_at": "2026-12-08"
    }
  ]
}
```

- `relation`: `exactMatch`, `broadMatch`, `narrowMatch`, `relatedMatch`, `homonym` or `none`.
- `action`: `confirm`, `change` (the reviewer chose a different relation from the proposal), `approve_group` (a reviewed one-to-many merge) or `split`.
- `scholar_review`: an optional annotation by the owner. `requested: true` with a `question` marks the decision for a scholar. `status` is `none`, `pending`, `confirmed` or `revised`, and `scholar_note` holds the scholar's answer. A pending annotation does not block the build. A `revised` status means the owner updates the decision itself, and the page can show which decisions a scholar has checked.
- `source_hash`: a hash of each source topic's title and Ayah set. If a source topic is corrected later, the build flags every decision that points to it for re-review, instead of silently reusing it.

## 8. Publication Rules

- **Only reviewed decisions are published as results.** The automatic candidates report is labelled «مرشحات آلية أولية — لم تُراجَع بعد» and is never shown as quality or agreement figures (done in PR #12, G3).
- Public numbers about the Combined Index (merged topics, links, conflicts) come from `data/combined_index_decisions.json` only.
- Do not describe single-Ayah citations as more "precise" than ranges. A range is the author's choice of a passage, not a weakness.
- **Credit:** the Combined Index page names both books and their authors, says that it is a derived arrangement and not a printed work, and links to this methodology.

## 9. Evidence: Why These Rules (Review 3 of 7a v1)

The 7a v1 report (PR #11) classified pairs independently, with no group rules. Checked on its output:

| Problem in 7a v1 | Measured | Rule that fixes it |
| :-- | :-- | :-- |
| Pairs chain into merge groups | 137 Book 1 and 168 Book 2 topics appear in more than one pair. Merging every proposed pair would give 108 groups of 3–12 topics; the largest (12) joins «كيفية الدعاء», «القبلة», «صفات المصلين» and «التهجد وقيام الليل» through the umbrella topic «الحض عليها» (113 Ayahs) | G1–G3 |
| One shared Ayah treated as strong evidence | 152 of the 285 "auto-merge" pairs rest on a single Ayah; 33 different-title pairs have ≤ 3 Ayahs and dissimilar titles («المذل» ↔ «مالك الملك», «غافر الذنب» ↔ «قابل التوب») | Small-topic class, E3, R2, N1–N2 |
| Small topic paired with an umbrella topic | 46 of the 127 "one-to-many" pairs have J < 0.10 (for example «بديع السماوات» (2) inside «وحدانيته» (509)) | B1 (size ratio), umbrella class |
| "Conflict" mixes three cases | Of 83: 23 share no Ayah (homonyms such as «الرحمة», «الحق»); 12 are one book citing in more detail («غزوة تبوك»: all of Book 2's 6 Ayahs are among Book 1's 58); 48 are genuine conflicts | H1–H2, E2, X1 (tier C) |
| Path similarity polluted by outline words | Mid-path words such as «أولاً» and «ثانياً» count as shared tokens | Context = chapter mapping (§5), not raw path tokens |

## 10. Owner Decisions

| Question | Decision (7 Dec 2026) |
| :-- | :-- |
| Use the SKOS relations, merging only `exactMatch` | ✅ Yes |
| Conservative default: when in doubt, keep topics separate and add a "see also" link | ✅ Yes |
| Hide or relabel unreviewed numbers on public pages | ✅ Done in PR #12 (G3): removed from the statistics page; the candidates report is labelled preliminary |
| Downloads from release files; the small PDFs back on Pages | ✅ Done in PR #12 (G1, G2) |
| Tree backbone: Book 1's 15 main topics, with new headings where nothing fits | ✅ Yes |
| Canonical title: the clearer title, the other as alias; a tie goes to Book 1 | ✅ Yes |
| Who reviews tier C and the name lists | ✅ The owner, with an optional `scholar_review` annotation on any decision for a scholar to check later |
| English name of the page | ✅ **Combined Index** (Arabic: الفهرس المجمع) |
| Combined DB contents | ✅ Without the Quran text: `combined_index.db` stores links only and joins `quran_topics.db` for the Ayah text |

## 11. Implementation Checklist (7a v2)

`scripts/combined_index/match_topics.py` is updated to this methodology before any review starts:

- [ ] Context from the chapter mapping (§5) instead of raw path tokens.
- [ ] Size classes (small, umbrella), size ratio, and both containments in every pair.
- [ ] `data/combined_index_name_lists.json` (curated, owner-reviewed) and rules N1–N2.
- [ ] Rules E1–E4, H1–H2, X1, B1, R1–R2 in order; each pair records its `rule` and `tier`.
- [ ] Group rules G1–G3: no topic in two `exactMatch` groups; demoted pairs listed for review.
- [ ] The decisions file supports the optional `scholar_review` annotation (§7).
- [ ] The report shows counts per relation, per rule and per tier, and the tier A sample (seeded).
- [ ] **Tests:**
  - every citing topic is accounted for;
  - no `exactMatch` group has more than one topic per book without `approve_group`;
  - no name-list pair is proposed through Ayah overlap alone;
  - every tier A pair meets E1/N1;
  - the build is deterministic, and `rebuild_all.py --check` passes.
