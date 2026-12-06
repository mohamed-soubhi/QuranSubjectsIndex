#!/usr/bin/env python3
"""Export curated Markdown (`mujam_curated.md`) and book-layout HTML (`mujam_book.html`)
for معجم مواضيع القرآن الكريم directly from `mujam_curated.json`.

Design reference: mirrors Book 1's `book.html` + `assets/book.js` + `assets/ayah-popover.js`
(2-column RTL printed-book replica, page-by-page navigation, single-page mode, normalized
Arabic in-page search, interactive RasmUthmani Ayah text popovers, cross-topic hover tags
with in-book topic jumping, and inline scholarly errata / extraction-fix notations).

Follows Marqoom Quranic data and terminology standards (`riwayah: hafs_an_asim`).
"""

from __future__ import annotations

import html
import json
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.quran_metadata import SURAHS, TOTAL_AYAHS_HAFFS_KUFI, TOTAL_SURAHS

CURATED_JSON = REPO_ROOT / "data/mujam_curated.json"
OUT_MD = REPO_ROOT / "data/mujam_curated.md"
OUT_HTML = REPO_ROOT / "mujam_book.html"
OUT_HTML_EN = REPO_ROOT / "mujam_book_en.html"

AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"

# Photographically verified column/page continuation splits across all 30 content pages (p.3-p.32).
# Each entry maps (dest_page, dest_col) -> (carrying_topic_id, first_surah_in_col, first_ayah_in_col),
# verified directly against the rendered 220-DPI scans of `muallim-tajwid معجم مواضيع القرأن.pdf`.
# A topic that spans multiple columns (e.g. t0838 across p.28 R -> p.28 L -> p.29 R) lists each split in order.
COLUMN_SPLITS: List[Tuple[int, str, str, int, int]] = [
    (6, "right", "t0189", 42, 10),
    (6, "left", "t0195", 5, 54),
    (7, "right", "t0204", 3, 134),
    (7, "left", "t0211", 47, 32),
    (8, "right", "t0224", 9, 73),
    (8, "left", "t0231", 40, 47),
    (9, "right", "t0246", 25, 11),
    (10, "right", "t0268", 23, 72),
    (10, "left", "t0273", 16, 41),
    (11, "right", "t0288", 52, 62),
    (11, "left", "t0306", 2, 270),
    (13, "right", "t0333", 42, 40),
    (13, "left", "t0340", 13, 18),
    (14, "right", "t0351", 82, 10),
    (14, "left", "t0371", 17, 82),
    (15, "right", "t0376", 36, 21),
    (16, "right", "t0406", 60, 3),
    (17, "right", "t0439", 9, 17),
    (17, "left", "t0463", 40, 76),
    (18, "right", "t0477", 11, 6),
    (18, "left", "t0496", 53, 31),
    (20, "right", "t0541", 45, 21),
    (20, "left", "t0554", 22, 58),
    (21, "left", "t0591", 15, 35),
    (22, "right", "t0599", 18, 54),
    (22, "left", "t0622", 16, 90),
    (23, "left", "t0651", 16, 42),
    (24, "left", "t0678", 2, 205),
    (25, "right", "t0689", 9, 34),
    (26, "left", "t0750", 9, 69),
    (27, "right", "t0772", 29, 32),
    (27, "left", "t0801", 4, 156),
    (28, "right", "t0819", 17, 90),
    (28, "left", "t0838", 6, 158),
    (29, "right", "t0838", 32, 11),
    (29, "left", "t0839", 3, 21),
    (30, "left", "t0843", 3, 196),
    (31, "right", "t0843", 81, 15),
    (31, "left", "t0846", 3, 130),
    (32, "right", "t0847", 15, 16),
    (32, "left", "t0852", 20, 117),
]


def to_ar_digits(n: int) -> str:
    return "".join(AR_DIGITS[int(ch)] for ch in str(n))


def group_refs_in_order(refs: List[Dict[str, Any]]) -> List[Tuple[int, List[Dict[str, Any]]]]:
    """Group consecutive refs belonging to the same Surah while preserving exact printed order."""
    groups: List[Tuple[int, List[Dict[str, Any]]]] = []
    for r in refs:
        s = int(r["surah_number"])
        if groups and groups[-1][0] == s:
            groups[-1][1].append(r)
        else:
            groups.append((s, [r]))
    return groups


def format_ref_md(refs: List[Dict[str, Any]]) -> str:
    """Format a topic's refs cleanly in authentic book style: `٢/٢٨ و ٢٩ ـ ٣/(١ ـ ٧)`."""
    if not refs:
        return ""
    parts: List[str] = []
    for s, items in group_refs_in_order(refs):
        s_str = to_ar_digits(s)
        ayah_tokens: List[str] = []
        for r in items:
            a1, a2 = int(r["ayah_from"]), int(r["ayah_to"])
            tok = to_ar_digits(a1) if a1 == a2 else f"({to_ar_digits(a1)} ـ {to_ar_digits(a2)})"
            if r.get("is_erratum"):
                tok += " ⚠"
            ayah_tokens.append(tok)
        parts.append(f"**{s_str}**/" + " و ".join(ayah_tokens))
    return " ـ ".join(parts)


def build_markdown(doc: Dict[str, Any]) -> str:
    meta = doc["metadata"]
    stats = meta["statistics"]
    fm = doc.get("front_matter", {})
    topics = doc["topics"]

    lines: List[str] = [
        f"# {meta['title']}",
        "",
        f"> **إعداد:** {meta['author']} &bull; **إشراف وتقديم:** {meta['supervisor']}  ",
        f"> **الأصل المصوّر:** `{meta['source_pdf']}`  ",
        f"> **المعيار القرآني:** العد الكوفي — رواية حفص عن عاصم (`riwayah: {meta['riwayah']}` — **{TOTAL_SURAHS} سورة**، **{TOTAL_AYAHS_HAFFS_KUFI:,} آية**)  ",
        f"> **الإحصاءات المعتمدة:** **{stats['citing_topics']}** موضوعاً محيلاً ({stats['total_nodes']} عقدة هيكلية) &bull; **{stats['total_citations']:,}** إحالة (**{stats['valid_rate_pct']}٪** صالحة) &bull; تغطية **{stats['unique_ayahs_covered']:,} / {TOTAL_AYAHS_HAFFS_KUFI:,} آية ({stats['unique_ayah_coverage_pct']}٪)** في **{stats['unique_surahs_covered']} سورة**  ",
        f"> **السياسة التحريرية:** الإبقاء على نص الكتاب المطبوع كما هو حرفياً + توثيق **{stats['confirmed_source_misprints_topics']}** استدراكاً مطبعياً في الأصل و**{stats['extraction_fixes_applied']}** تصحيح قراءة آلية.",
        "",
        "---",
        "",
        "## فهرس الأبواب",
        "",
        "- [التقديم (ص ٢)](#التقديم-ص-٢)",
    ]

    for t in topics:
        if t["kind"] == "bab":
            lines.append(f"- {t['title']} (ص {to_ar_digits(t['page'])})")

    lines.extend([
        "",
        "---",
        "",
        "## التقديم (ص ٢)",
        "",
    ])
    if fm.get("preface_by"):
        lines.append(f"### {fm['preface_by']}")
        lines.append("")
    for para in fm.get("preface", []):
        lines.append(para)
        lines.append("")

    lines.extend(["---", ""])

    # Render all 868 nodes in exact book order
    col_ar = {"right": "أيمن", "left": "أيسر"}
    for t in topics:
        kind = t["kind"]
        depth = int(t.get("depth", 0))
        title = t["title"]
        pg_tag = f"ص {to_ar_digits(t['page'])} {col_ar.get(t['column'], t['column'])}"
        tid = t["id"]
        refs = t.get("refs", [])
        refs_str = format_ref_md(refs)

        if kind == "bab":
            lines.append(f"## {title} <sub>(`{tid}` &bull; {pg_tag})</sub>")
            lines.append("")
        elif kind == "fasl":
            lines.append(f"### {title} <sub>(`{tid}` &bull; {pg_tag})</sub>")
            lines.append("")
        elif kind == "section":
            lines.append(f"#### {title} <sub>(`{tid}` &bull; {pg_tag})</sub>")
            lines.append("")
        else:
            indent = "  " * max(0, depth - 2)
            if refs_str:
                lines.append(f"{indent}- **{title}:** {refs_str} <sub>(`{tid}` &bull; {pg_tag})</sub>")
            else:
                lines.append(f"{indent}- **{title}** <sub>(`{tid}` &bull; {pg_tag})</sub>")

        # Append inline scholarly errata & extraction-fix notes right under the topic
        for err in t.get("errata_notes", []):
            sug = f" — **المقصود المرجّح:** `{err['suggested_ref']}`" if err.get("suggested_ref") else ""
            lines.append(f"  > ⚠ **استدراك مطبعي في الأصل:** {err['note_ar']}{sug}")
        for fx in t.get("extraction_fixes", []):
            lines.append(f"  > ✎ **تصحيح قراءة آلية:** {fx['reason_ar']}")

        if kind in ("bab", "fasl", "section") and refs_str:
            lines.append(f"{refs_str}")
            lines.append("")

    # Appendices
    lines.extend([
        "",
        "---",
        "",
        "## ملحق أ: سجل الاستدراكات والأخطاء المطبعية المؤكدة في الأصل (30 موضوعاً)",
        "",
        "للتفاصيل المصوّرة الكاملة راجع [ERRATA_REPORT.md](../mujam_mawadi_alquran/ERRATA_REPORT.md) أو [تقرير الاستدراكات HTML](../reports/mujam_errata.html).",
        "",
        "| # | الصفحة | المعرّف | الموضوع | المطبوع حرفياً | المقصود المرجّح |",
        "| :---: | :---: | :---: | :--- | :--- | :--- |",
    ])
    for i, e in enumerate(meta.get("confirmed_source_misprints", []), 1):
        lines.append(
            f"| {i} | ص {to_ar_digits(e['page'])} | `{e['topic_id']}` | {e['title']} | `{e['printed']}` | `{e['suggested_ref']}` |"
        )

    lines.extend([
        "",
        "## ملحق ب: سجل تصحيحات القراءة الآلية (12 موضوعاً)",
        "",
        "| # | الصفحة | المعرّف | الموضوع | قبل التصحيح | بعد التصحيح (مطابق للمطبوع) |",
        "| :---: | :---: | :---: | :--- | :--- | :--- |",
    ])
    for i, fx in enumerate(meta.get("extraction_fixes", []), 1):
        lines.append(
            f"| {i} | ص {to_ar_digits(fx['page'])} | `{fx['topic_id']}` | {fx['title']} | {fx['before']} | {fx['after']} |"
        )

    lines.append("")
    return "\n".join(lines)


def render_refs_html(refs: List[Dict[str, Any]], tid: str) -> str:
    if not refs:
        return ""
    groups = group_refs_in_order(refs)
    group_htmls: List[str] = []
    for s, items in groups:
        s_name = SURAHS[s]["name"] if s in SURAHS else "سورة غير موجودة"
        s_title = f"سورة {s_name} ({s})" if s in SURAHS else f"رقم سورة غير موجود ({s})"
        s_ar = to_ar_digits(s)
        ayah_htmls: List[str] = []
        for r in items:
            a1, a2 = int(r["ayah_from"]), int(r["ayah_to"])
            label = to_ar_digits(a1) if a1 == a2 else f"({to_ar_digits(a1)} ـ {to_ar_digits(a2)})"
            is_err = bool(r.get("is_erratum"))
            cls = "a-ref a-erratum" if is_err else "a-ref"
            extra = ""
            if is_err:
                note_attr = html.escape(r.get("erratum_note", ""), quote=True)
                sug_attr = html.escape(r.get("suggested_ref", ""), quote=True)
                extra = f' data-erratum="1" data-erratum-note="{note_attr}" data-suggested="{sug_attr}"'
                label = f"{label}⚠"
            tip = "تنبيه مطبعي — اضغط للتفاصيل" if is_err else ("عرض نص الآية والمواضيع" if a1 == a2 else "عرض نص الآيات والمواضيع")
            ayah_htmls.append(
                f'<span class="{cls}" data-s="{s}" data-from="{a1}" data-to="{a2}" data-tid="{tid}"{extra} title="{tip}">{label}</span>'
            )
        group_htmls.append(
            f'<bdi class="s" title="{html.escape(s_title, quote=True)}">{s_ar}</bdi><span class="slash">/</span>'
            + " <span class=\"waw\">و</span> ".join(ayah_htmls)
        )
    return ' <span class="sep">ـ</span> '.join(group_htmls)


def render_topic_html(t: Dict[str, Any], refs_override: List[Dict[str, Any]] | None = None) -> str:
    tid = t["id"]
    kind = t["kind"]
    title = html.escape(t["title"])
    refs = t.get("refs", []) if refs_override is None else refs_override
    refs_html = render_refs_html(refs, tid)

    badges: List[str] = []
    if t.get("errata_notes"):
        notes_joined = " | ".join(e["note_ar"] for e in t["errata_notes"])
        badges.append(
            f'<a class="ed-badge ed-err" href="reports/mujam_errata.html#err-{tid}" title="{html.escape(notes_joined, quote=True)}">⚠ استدراك</a>'
        )
    if t.get("extraction_fixes"):
        fx_joined = " | ".join(f["reason_ar"] for f in t["extraction_fixes"])
        badges.append(
            f'<span class="ed-badge ed-fix" title="{html.escape(fx_joined, quote=True)}">✎ مصحّح آلياً</span>'
        )
    badge_str = (" " + " ".join(badges)) if badges else ""

    if kind == "bab":
        out = f'<div class="title" data-tid="{tid}" id="{tid}">{title}{badge_str}</div>'
        if refs_html:
            out += f'<div class="entry"><span class="l">{refs_html}</span></div>'
        return out
    if kind == "fasl":
        out = f'<div class="section" data-tid="{tid}" id="{tid}">{title}{badge_str}</div>'
        if refs_html:
            out += f'<div class="entry"><span class="l">{refs_html}</span></div>'
        return out
    if kind == "section":
        out = f'<div class="sub" data-tid="{tid}" id="{tid}">{title}{badge_str}</div>'
        if refs_html:
            out += f'<div class="entry"><span class="l">{refs_html}</span></div>'
        return out

    # number / letter / other leaf or sub-container
    depth_cls = f"d-{min(int(t.get('depth', 3)), 5)}"
    if refs_html:
        return (
            f'<div class="entry {depth_cls}" id="{tid}">'
            f'<h3 data-tid="{tid}">{title}:</h3>{badge_str} '
            f'<span class="l">{refs_html}</span>'
            f'</div>'
        )
    return f'<div class="sub-head {depth_cls}" data-tid="{tid}" id="{tid}">{title}:{badge_str}</div>'


def render_continuation_html(t: Dict[str, Any], cont_refs: List[Dict[str, Any]]) -> str:
    """Render a column/page continuation block at the top of the receiving column (matching Book 1)."""
    tid = t["id"]
    title = html.escape(t["title"])
    refs_html = render_refs_html(cont_refs, tid)
    return (
        f'<div class="continuation-block" data-cont-tid="{tid}">'
        f'<div class="continuation-header"><span class="c-badge" onclick="goToTopicById(\'{tid}\')" title="الانتقال إلى بداية الموضوع">تابع: {title}</span></div>'
        f'<div class="entry"><span class="l">{refs_html}</span></div>'
        f'</div>'
    )


def compute_column_segments(topics: List[Dict[str, Any]]) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[Tuple[int, str], List[Tuple[Dict[str, Any], List[Dict[str, Any]]]]]]:
    """Split multi-column/multi-page topics using verified COLUMN_SPLITS.

    Returns:
      - head_refs_by_tid: refs remaining in the topic's starting (page, col)
      - cont_by_slot: mapping (dest_page, dest_col) -> list of (topic, refs_slice) to prepend at column top
    """
    by_id = {t["id"]: t for t in topics}
    splits_by_tid: Dict[str, List[Tuple[int, str, int, int]]] = {}
    for dest_p, dest_c, tid, s_num, a_from in COLUMN_SPLITS:
        splits_by_tid.setdefault(tid, []).append((dest_p, dest_c, s_num, a_from))

    head_refs_by_tid: Dict[str, List[Dict[str, Any]]] = {}
    cont_by_slot: Dict[Tuple[int, str], List[Tuple[Dict[str, Any], List[Dict[str, Any]]]]] = {}

    for tid, sp_list in splits_by_tid.items():
        t = by_id[tid]
        refs = t["refs"]
        cut_indices: List[Tuple[int, int, str]] = []
        search_from = 0
        for dest_p, dest_c, s_num, a_from in sp_list:
            found = None
            for i in range(search_from, len(refs)):
                if refs[i]["surah_number"] == s_num and refs[i]["ayah_from"] == a_from:
                    found = i
                    break
            assert found is not None, f"Split point ({s_num}:{a_from}) not found in {tid} for ({dest_p}, {dest_c})"
            cut_indices.append((found, dest_p, dest_c))
            search_from = found + 1

        head_refs_by_tid[tid] = refs[: cut_indices[0][0]]
        for idx_k, (start_i, dest_p, dest_c) in enumerate(cut_indices):
            end_i = cut_indices[idx_k + 1][0] if idx_k + 1 < len(cut_indices) else len(refs)
            cont_by_slot.setdefault((dest_p, dest_c), []).append((t, refs[start_i:end_i]))

    return head_refs_by_tid, cont_by_slot


def build_html(doc: Dict[str, Any], lang: str = "ar") -> str:
    meta = doc["metadata"]
    stats = meta["statistics"]
    fm = doc.get("front_matter", {})
    topics = doc["topics"]

    # Build reverse index: "surah:ayah" -> list of citing topic IDs (unique, preserving book order)
    # and compact topic metadata table for instant hover cross-topic tags!
    topics_meta: Dict[str, List[Any]] = {}
    ayah_to_tids: Dict[str, List[str]] = {}
    abwab: List[Tuple[str, str, int]] = []

    for t in topics:
        tid = t["id"]
        if t["kind"] == "bab":
            abwab.append((tid, t["title"], int(t["page"])))
        if t["refs"]:
            path = t.get("path", [])
            parent_ctx = path[-2] if len(path) >= 2 else ""
            topics_meta[tid] = [t["title"], int(t["page"]), parent_ctx]
            seen_local = set()
            for r in t["refs"]:
                if not r["valid"]:
                    continue
                s = int(r["surah_number"])
                for a in range(int(r["ayah_from"]), int(r["ayah_to"]) + 1):
                    key = f"{s}:{a}"
                    if key not in seen_local:
                        seen_local.add(key)
                        ayah_to_tids.setdefault(key, []).append(tid)

    # Group topics by page -> (right_list, left_list) + exact verified column continuation splits
    by_page: Dict[int, Dict[str, List[Dict[str, Any]]]] = OrderedDict()
    for p in range(3, 33):
        by_page[p] = {"right": [], "left": []}
    for t in topics:
        p = int(t["page"])
        col = t["column"] if t["column"] in ("right", "left") else "right"
        by_page.setdefault(p, {"right": [], "left": []})[col].append(t)

    head_refs_by_tid, cont_by_slot = compute_column_segments(topics)

    # Render Page 2 (Preface)
    preface_paras = "".join(f"<p>{html.escape(p)}</p>" for p in fm.get("preface", []))
    sections_html: List[str] = [
        f"""
        <section class="book-page preface-page" data-page="2" id="page-2">
          <div class="page-running-head">
            <span>فهرس مواضيع القرآن الكريم</span>
            <span>معجم مواضيع القرآن الكريم</span>
          </div>
          <div class="preface-body">
            <div class="book-calligraphy">معجم مواضيع القرآن الكريم</div>
            <div class="book-credits">إعداد: <strong>{html.escape(meta['author'])}</strong> &nbsp;&bull;&nbsp; إشراف وتقديم: <strong>{html.escape(meta['supervisor'])}</strong></div>
            <h2 class="preface-heading">{html.escape(fm.get('preface_by', 'تقديم'))}</h2>
            {preface_paras}
          </div>
          <footer class="page-footer">٢</footer>
        </section>
        """
    ]

    # Render Pages 3..32 in authentic 2-column RTL printed-book layout with exact column continuations
    for p, cols in by_page.items():
        right_parts = [
            render_continuation_html(ct, crefs) for ct, crefs in cont_by_slot.get((p, "right"), [])
        ] + [
            render_topic_html(t, head_refs_by_tid.get(t["id"])) for t in cols["right"]
        ]
        left_parts = [
            render_continuation_html(ct, crefs) for ct, crefs in cont_by_slot.get((p, "left"), [])
        ] + [
            render_topic_html(t, head_refs_by_tid.get(t["id"])) for t in cols["left"]
        ]
        right_html = "\n".join(right_parts)
        left_html = "\n".join(left_parts)
        page_banner = (
            '<div class="page3-banner">معجم مواضيع القرآن الكريم</div>' if p == 3 else ""
        )
        p_ar = to_ar_digits(p)
        sections_html.append(
            f"""
            <section class="book-page" data-page="{p}" id="page-{p}">
              <div class="page-running-head">
                <span>فهرس مواضيع القرآن الكريم</span>
                <span>معجم مواضيع القرآن الكريم</span>
              </div>
              {page_banner}
              <div class="cols">
                <div class="col-right">{right_html}</div>
                <div class="col-left">{left_html}</div>
              </div>
              <footer class="page-footer">{p_ar}</footer>
            </section>
            """
        )

    is_en = lang == "en"

    if is_en:
        page_options = ['<option value="2">Page 2 — Introduction</option>'] + [
            f'<option value="{p}">Page {p}</option>' for p in range(3, 33)
        ]
        bab_options = ['<option value="">— Jump to Chapter (Bab) —</option>', '<option value="page-2">Introduction (p. 2)</option>'] + [
            f'<option value="{tid}">{html.escape(title)} (p. {pg})</option>'
            for tid, title, pg in abwab
        ]
    else:
        page_options = ['<option value="2">صفحة ٢ — التقديم</option>'] + [
            f'<option value="{p}">صفحة {to_ar_digits(p)}</option>' for p in range(3, 33)
        ]
        bab_options = ['<option value="">— انتقل إلى باب —</option>', '<option value="page-2">التقديم (ص ٢)</option>'] + [
            f'<option value="{tid}">{html.escape(title)} (ص {to_ar_digits(pg)})</option>'
            for tid, title, pg in abwab
        ]

    surah_names_js = json.dumps({str(k): v["name"] for k, v in SURAHS.items()}, ensure_ascii=False)
    surah_counts_js = json.dumps({str(k): int(v["total_ayahs"]) for k, v in SURAHS.items()}, ensure_ascii=False)
    topics_meta_js = json.dumps(topics_meta, ensure_ascii=False, separators=(",", ":"))
    ayah_topics_js = json.dumps(ayah_to_tids, ensure_ascii=False, separators=(",", ":"))

    html_lang = "en" if is_en else "ar"
    html_dir = "ltr" if is_en else "rtl"
    page_title = (
        "Mujam Mawadi Al-Quran — Exact Digital Book Replica | QuranSubjectsIndex"
        if is_en
        else "معجم مواضيع القرآن الكريم — النسخة الرقمية المطابقة للأصل الورقي"
    )
    meta_desc = (
        "Verified digital replica of the printed Mujam Mawadi Al-Quran book (pages 2 to 32, dual-column Arabic layout) with English navigation, RasmUthmani Ayah text popovers, topic tags, and documented errata."
        if is_en
        else "النسخة الرقمية المدقّقة والمطابقة لصفحات كتاب معجم مواضيع القرآن الكريم (الصفحات ٢ إلى ٣٢)، بالعمودين، مع نصوص الآيات بالرسم العثماني ووسوم المواضيع والاستدراكات الموثّقة."
    )
    canonical_url = (
        "https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book_en.html"
        if is_en
        else "https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book.html"
    )
    ui_font_stack = (
        "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"
        if is_en
        else "'Cairo', -apple-system, BlinkMacSystemFont, sans-serif"
    )
    notice_border_css = (
        "border-left: 4px solid var(--primary); border-right: 1px solid #cbd5e1;"
        if is_en
        else "border-right: 4px solid var(--primary);"
    )
    popover_dir_css = "direction: ltr; text-align: left;" if is_en else "direction: rtl; text-align: right;"

    nav_aria = "Main navigation" if is_en else "التنقل الرئيسي"
    nav_brand_href = "index_en.html" if is_en else "index.html"
    nav_brand_text = "Mujam Mawadi Al-Quran" if is_en else "معجم مواضيع القرآن الكريم"
    if is_en:
        nav_links_html = """        <a class="nav-link" href="index_en.html">Home</a>
        <a class="nav-link" href="fahras_book_en.html">Book 1: Fahras</a>
        <a class="nav-link active" href="mujam_book_en.html" aria-current="page">Book 2: Mujam</a>
        <a class="nav-link" href="mujam_stats_en.html">Statistics</a>
        <a class="nav-link" href="combined_stats_en.html">Combined</a>
        <a class="nav-link" href="developers_en.html">Developers</a>
        <a class="nav-link nav-lang-btn" href="mujam_book.html" lang="ar" hreflang="ar">العربية</a>"""
        h1_text = "Mujam Mawadi Al-Quran — Verified Digital Book Replica (Pages 2–32)"
        bab_aria = "Jump to chapter"
        prev_btn_text = "← Previous"
        page_aria = "Select page"
        next_btn_text = "Next →"
        mode_single_text = "Single Page View"
        mode_all_text = "All Pages View"
        filter_aria = "Search Arabic topics or Surah:Ayah reference"
        filter_placeholder = "Search Arabic topics or 2:255..."
        prev_match_title = "Previous match"
        next_match_title = "Next match"
        clear_search_title = "Clear search"
        mobile_toggle_aria = "Toggle navigation menu"
        notice_html = f"""      <div>
        <strong>Verified Digital Replica of the Printed Arabic Book (pp. 2–32):</strong>
        {stats['citing_topics']} citing topics &bull; {stats['total_citations']:,} citations ({stats['valid_rate_pct']}% valid) &bull; {stats['unique_ayahs_covered']:,} / {TOTAL_AYAHS_HAFFS_KUFI:,} Ayahs ({stats['unique_ayah_coverage_pct']}%).
        Tap or click any Ayah number to read its <strong>RasmUthmani text</strong> and <strong>all linked topics</strong>. Printed Arabic headings and Ayah texts are preserved verbatim.
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <a class="notice-pill warn" href="reports/mujam_errata.html">⚠ {stats['confirmed_source_misprints_topics']} documented errata (AR)</a>
        <span class="notice-pill">✎ {stats['extraction_fixes_applied']} verified OCR fixes</span>
        <a class="notice-pill" href="mujam_mawadi_alquran/muallim-tajwid.pdf" target="_blank" rel="noopener">📄 Full Scan PDF</a>
        <a class="notice-pill" href="developers_en.html#downloads">⬇ Data &amp; Reports</a>
      </div>
      <div style="width:100%;font-size:0.8rem;color:#475569;border-top:1px dashed #cbd5e1;padding-top:7px;margin-top:2px;">
        <strong>Credits &amp; Contact:</strong> <em>Mujam Mawadi Quran</em> — prepared by <strong>Muhammad Fayiz Kamil</strong>, reviewed and introduced by <strong>Dr. Ali Abu Al-Khayr</strong> (appended to <em>Muallim Tajwid</em> Mushaf). Published openly to serve Quranic scholarship after being unable to reach the authors; we warmly welcome contact from the authors, rights holders, and readers via
        <a href="https://github.com/mohamed-soubhi/QuranSubjectsIndex/issues" target="_blank" rel="noopener" style="color:#0f5c4c;font-weight:700;">GitHub Issues</a>.
      </div>"""
        popover_init_title = "Quranic Ayah Text"
        popover_close_aria = "Close"
        popover_init_loading = "Loading Ayah text..."
    else:
        nav_links_html = """        <a class="nav-link" href="index.html">الرئيسية</a>
        <a class="nav-link" href="fahras_book.html">الفهرس (الكتاب الأول)</a>
        <a class="nav-link active" href="mujam_book.html" aria-current="page">المعجم (الكتاب الثاني)</a>
        <a class="nav-link" href="mujam_stats.html">الإحصائيات</a>
        <a class="nav-link" href="combined_stats.html">المدمجة</a>
        <a class="nav-link" href="developers.html">للمطورين</a>
        <a class="nav-link nav-lang-btn" href="mujam_book_en.html" lang="en" hreflang="en">English</a>"""
        h1_text = "معجم مواضيع القرآن الكريم — النسخة الرقمية المطابقة للأصل الورقي"
        bab_aria = "الانتقال إلى باب"
        prev_btn_text = "→ السابقة"
        page_aria = "اختر صفحة"
        next_btn_text = "التالية ←"
        mode_single_text = "عرض صفحة واحدة"
        mode_all_text = "عرض كل الصفحات"
        filter_aria = "ابحث في المواضيع أو رقم السورة والآية"
        filter_placeholder = "ابحث في المواضيع أو 2:255..."
        prev_match_title = "النتيجة السابقة"
        next_match_title = "النتيجة التالية"
        clear_search_title = "مسح البحث"
        mobile_toggle_aria = "قائمة التصفح"
        notice_html = f"""      <div>
        <strong>النسخة الرقمية المدقّقة المطابقة للأصل الورقي (ص ٢ – ص ٣٢):</strong>
        {stats['citing_topics']} موضوعاً محيلاً &bull; {stats['total_citations']:,} إحالة ({stats['valid_rate_pct']}٪ صالحة) &bull; {stats['unique_ayahs_covered']:,} / {TOTAL_AYAHS_HAFFS_KUFI:,} آية ({stats['unique_ayah_coverage_pct']}٪).
        اضغط على أي رقم آية لعرض <strong>نصها بالرسم العثماني</strong> و<strong>جميع المواضيع المرتبطة بها</strong>.
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <a class="notice-pill warn" href="reports/mujam_errata.html">⚠ {stats['confirmed_source_misprints_topics']} استدراكاً مطبعياً موثّقاً</a>
        <span class="notice-pill">✎ {stats['extraction_fixes_applied']} تصحيح قراءة آلية</span>
        <a class="notice-pill" href="mujam_mawadi_alquran/muallim-tajwid.pdf" target="_blank" rel="noopener">📄 المصحف المصوّر PDF</a>
        <a class="notice-pill" href="developers.html#downloads">⬇ البيانات والتقارير</a>
      </div>
      <div style="width:100%;font-size:0.8rem;color:#475569;border-top:1px dashed #cbd5e1;padding-top:7px;margin-top:2px;">
        <strong>الحقوق والتواصل:</strong> معجم مواضيع القرآن الكريم — إعداد: <strong>محمد فايز كامل</strong>، مراجعة وتقديم: <strong>الدكتور علي أبو الخير</strong> (ملحق بمصحف «معلم التجويد»). نُشرت هذه النسخة الرقمية المفتوحة لخدمة القرآن الكريم وباحثي علومه بعد تعذر الوصول إلى المؤلفين، ونرحب بتواصل أصحاب الحقوق والقراء وتصويباتهم عبر
        <a href="https://github.com/mohamed-soubhi/QuranSubjectsIndex/issues" target="_blank" rel="noopener" style="color:#0f5c4c;font-weight:700;">GitHub Issues</a>.
      </div>"""
        popover_init_title = "نص الآية الكريمة"
        popover_close_aria = "إغلاق"
        popover_init_loading = "جاري تحميل نص الآية..."

    js_ui = json.dumps(
        {
            "isEn": is_en,
            "modeSingle": mode_single_text,
            "modeAll": mode_all_text,
            "pagePrefix": "p. " if is_en else "ص ",
            "moreSuffix": " more" if is_en else " أخرى",
            "statsUrl": "mujam_stats_en.html" if is_en else "mujam_stats.html",
            "statsLinkLabel": "📊 View Ayah in Mujam Statistics →" if is_en else "📊 عرض الآية في إحصائيات المعجم ←",
            "tagsHeaderPrefix": "Linked Topics in Mujam" if is_en else "المواضيع المرتبطة في المعجم",
            "bookBadge": "Book 2 · Mujam" if is_en else "",
            "loadingText": "Loading Quranic Ayah text..." if is_en else "جاري تحميل نص الآية الكريمة...",
            "erratumTitle": "⚠ Documented printed erratum:" if is_en else "⚠ استدراك مطبعي موثّق:",
            "suggestedLabel": "Likely intended:" if is_en else "المقصود المرجّح:",
            "erratumLinkLabel": "View in Errata Report →" if is_en else "عرض في تقرير الاستدراكات ←",
            "rangeTruncPrefix": "Showing first 8 Ayahs of " if is_en else "يعرض المقطع الأول (٨ آيات من أصل ",
            "rangeTruncSuffix": " in this range." if is_en else " آية في هذا المدى).",
            "serverRequired": (
                "Displaying RasmUthmani Ayah text requires a local server (<code>python -m http.server</code>) or browsing on GitHub Pages. Topic tags and errata below still work offline."
                if is_en
                else "يتطلب عرض نصوص الآيات بالرسم العثماني خادماً محلياً (<code>python -m http.server</code>) أو تصفح الموقع عبر GitHub Pages. وتعمل وسوم المواضيع والاستدراكات أدناه مباشرةً بدون خادم."
            ),
            "noText": "No text available for this reference." if is_en else "لا يتوفر نص لهذا الرقم.",
            "unknownSurah": "Invalid Surah" if is_en else "غير موجودة",
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="{html_lang}" dir="{html_dir}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{page_title}</title>
  <meta name="description" content="{meta_desc}" />
  <link rel="canonical" href="{canonical_url}" />
  <meta property="og:type" content="book" />
  <meta property="og:title" content="{page_title}" />
  <meta property="og:description" content="{meta_desc}" />
  <meta property="og:url" content="{canonical_url}" />
  <meta property="og:image" content="https://mohamed-soubhi.github.io/QuranSubjectsIndex/favicon.svg" />
  <meta property="og:locale" content="{'ar_SA' if html_lang == 'ar' else 'en_US'}" />
  <meta name="twitter:card" content="summary" />
  <link rel="alternate" hreflang="ar" href="https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book.html" />
  <link rel="alternate" hreflang="en" href="https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book_en.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <link rel="manifest" href="site.webmanifest" />
  <link rel="stylesheet" href="assets/site.css" />
  <script src="assets/theme.js"></script>
  <style>
    :root {{
      --primary: #10b981;
      --primary-dark: #059669;
      --crimson: #b3261e;
      --parchment: #fffdf4;
      --border-green: #2e7d4f;
      --font-ui: {ui_font_stack};
    }}
    body {{
      font-family: var(--font-quran);
      background: #e5e7eb;
      margin: 0;
      padding: var(--nav-height) 0 0 0;
      color: #111827;
    }}

    /* Secondary Book Controls Bar (matching Book 1) */
    .controls-bar {{
      position: sticky;
      top: var(--nav-height);
      z-index: 900;
      background: #1e293b;
      color: #f8fafc;
      padding: 8px 16px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.18);
      font-family: var(--font-ui);
    }}
    .controls-inner {{
      max-width: 1120px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .nav-controls {{
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 7px;
    }}
    .nav-select, .nav-input {{
      font-family: inherit;
      padding: 5px 10px;
      border-radius: 6px;
      border: 1px solid #475569;
      background: #0f172a;
      color: #f8fafc;
      font-size: 0.84rem;
      outline: none;
    }}
    .nav-select:focus, .nav-input:focus {{ border-color: var(--primary); }}
    .nav-btn {{
      font-family: inherit;
      background: #334155;
      color: #f8fafc;
      border: none;
      padding: 6px 11px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.84rem;
      font-weight: 600;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}
    .nav-btn:hover {{ background: #475569; }}
    .nav-btn.primary {{ background: var(--primary); color: #064e3b; font-weight: 700; }}
    .nav-btn.primary:hover {{ background: #34d399; }}

    .search-box {{
      display: inline-flex;
      align-items: center;
      background: #0f172a;
      border: 1px solid #475569;
      border-radius: 6px;
      padding: 0 4px;
      gap: 2px;
    }}
    .search-box:focus-within {{ border-color: var(--primary); }}
    .search-box .nav-input {{ border: none; background: transparent; padding: 5px 7px; width: 175px; }}
    .search-counter {{ font-size: 0.74rem; color: #94a3b8; padding: 0 5px; white-space: nowrap; }}
    .nav-btn-icon {{
      background: transparent;
      border: none;
      color: #94a3b8;
      cursor: pointer;
      padding: 3px 6px;
      border-radius: 4px;
      font-size: 0.82rem;
    }}
    .nav-btn-icon:hover {{ background: #334155; color: #fff; }}

    /* Book Container & Notice */
    .book-container {{
      max-width: 1040px;
      margin: 18px auto 64px;
      padding: 0 14px;
    }}
    .book-notice {{
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      {notice_border_css}
      border-radius: 8px;
      padding: 11px 16px;
      margin-bottom: 18px;
      font-family: var(--font-ui);
      font-size: 0.88rem;
      color: #334155;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }}
    .book-notice strong {{ color: #0f172a; }}
    .notice-pill {{
      background: #ecfdf5;
      color: #065f46;
      border: 1px solid #a7f3d0;
      padding: 2px 10px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 700;
      text-decoration: none;
    }}
    .notice-pill.warn {{ background: #fef3c7; color: #92400e; border-color: #fcd34d; }}

    /* Printed Book Page Sheet (faithful to معجم مواضيع القرآن الكريم) */
    section.book-page {{
      background: var(--parchment);
      max-width: 960px;
      margin: 24px auto;
      padding: 18px 22px 16px;
      border: 4px double var(--border-green);
      outline: 1px solid #9cc7ae;
      outline-offset: -8px;
      box-shadow: 0 10px 28px rgba(15, 45, 30, 0.14);
      border-radius: 3px;
      position: relative;
      scroll-margin-top: calc(var(--nav-height) + 64px);
    }}
    section.book-page.highlight-page {{
      outline: 4px solid var(--accent);
      box-shadow: 0 0 26px rgba(234, 88, 12, 0.4);
    }}
    .page-running-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: var(--font-ui);
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--border-green);
      border-bottom: 1px solid #c9decb;
      padding-bottom: 5px;
      margin-bottom: 14px;
    }}
    .page3-banner {{
      text-align: center;
      font-size: 2rem;
      font-weight: 700;
      color: var(--crimson);
      margin: 4px 0 14px;
      letter-spacing: 0.01em;
    }}
    .preface-body {{
      padding: 8px 24px 12px;
      font-size: 1.2rem;
      line-height: 2;
    }}
    .book-calligraphy {{
      text-align: center;
      font-size: 2.35rem;
      font-weight: 700;
      color: var(--crimson);
      margin-bottom: 6px;
    }}
    .book-credits {{
      text-align: center;
      font-family: var(--font-ui);
      font-size: 0.96rem;
      color: #334155;
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 1px dashed #cbd5e1;
    }}
    .preface-heading {{
      color: var(--border-green);
      font-size: 1.45rem;
      text-align: center;
      margin: 8px 0 14px;
    }}
    .preface-body p {{ margin: 0 0 10px; text-align: justify; }}

    /* Two-column RTL Grid matching the original scanned book */
    .cols {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0;
    }}
    .col-right {{ padding: 0 4px 0 18px; }}
    .col-left {{
      padding: 0 18px 0 4px;
      border-right: 1.5px solid #c55a53;
    }}
    @media (max-width: 780px) {{
      .cols {{ grid-template-columns: 1fr; }}
      .col-right, .col-left {{ padding: 0; border-right: none; }}
      .col-left {{ border-top: 1.5px dashed #c55a53; margin-top: 14px; padding-top: 14px; }}
    }}

    /* Book Typography Hierarchy */
    .title {{
      background: linear-gradient(135deg, #0f5c43, #1f7a5a);
      color: #ffffff;
      font-size: 1.45rem;
      text-align: center;
      padding: 5px 12px;
      margin: 8px 0 10px;
      font-weight: 700;
      border-radius: 4px;
      scroll-margin-top: calc(var(--nav-height) + 72px);
    }}
    .section {{
      font-size: 1.24rem;
      font-weight: 700;
      text-align: center;
      color: var(--crimson);
      background: #fdf2ec;
      border: 1px solid #f0c9c2;
      border-radius: 6px;
      margin: 10px auto 8px;
      padding: 2px 14px;
      width: fit-content;
      scroll-margin-top: calc(var(--nav-height) + 72px);
    }}
    .sub {{
      font-size: 1.15rem;
      font-weight: 700;
      color: var(--crimson);
      margin: 9px 0 4px;
      scroll-margin-top: calc(var(--nav-height) + 72px);
    }}
    .sub-head {{
      font-size: 1.08rem;
      font-weight: 700;
      color: #9b1c1c;
      margin: 6px 0 2px;
      scroll-margin-top: calc(var(--nav-height) + 72px);
    }}
    .entry {{
      margin: 3px 0 6px;
      font-size: 1.08rem;
      line-height: 1.85;
      scroll-margin-top: calc(var(--nav-height) + 72px);
    }}
    .entry h3 {{
      display: inline;
      margin: 0;
      font-size: 1.08rem;
      font-weight: 700;
      color: var(--crimson);
    }}
    .d-4, .d-5 {{ padding-right: 10px; }}
    .l {{ color: #1f2937; }}
    .s {{
      color: #0f5c43;
      font-weight: 700;
      cursor: help;
      padding: 0 1px;
    }}
    .s:hover {{ background: #d1fae5; border-radius: 3px; }}
    .slash {{ color: #64748b; margin: 0 1px; }}
    .waw {{ color: #475569; font-size: 0.94em; }}
    .sep {{ color: #94a3b8; margin: 0 2px; }}

    /* Interactive Ayah References */
    .a-ref {{
      cursor: pointer;
      border-bottom: 1px dotted rgba(16, 185, 129, 0.72);
      border-radius: 3px;
      padding: 0 2px;
      display: inline-block;
      transition: background 0.14s, color 0.14s;
    }}
    .a-ref:hover, .a-ref.active-ayah {{
      background: #d1fae5;
      color: #065f46;
      border-bottom: 1px solid #059669;
    }}
    .a-erratum {{
      background: #fef3c7;
      color: #92400e;
      border-bottom: 1.5px dashed #d97706;
      font-weight: 700;
    }}
    .a-erratum:hover, .a-erratum.active-ayah {{
      background: #fde68a;
      color: #78350f;
    }}

    /* Discreet Editorial & Continuation Badges (matching Book 1 book.html) */
    .continuation-block {{
      margin-bottom: 6px;
      padding-bottom: 4px;
      border-bottom: 1px dotted #d6d3c4;
    }}
    .continuation-header {{ margin: 0 0 4px; }}
    .c-badge {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 0.78rem;
      font-family: var(--font-ui);
      font-weight: 700;
      color: #065f46;
      background: #ecfdf5;
      border: 1px solid #a7f3d0;
      padding: 1px 8px;
      border-radius: 5px;
      cursor: pointer;
    }}
    .c-badge:hover {{ background: #d1fae5; }}
    .ed-badge {{
      display: inline-block;
      font-family: var(--font-ui);
      font-size: 0.68rem;
      font-weight: 700;
      padding: 0 6px;
      border-radius: 999px;
      vertical-align: middle;
      text-decoration: none;
      margin-right: 2px;
    }}
    .ed-err {{ background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }}
    .ed-err:hover {{ background: #fde68a; }}
    .ed-fix {{ background: #eff6ff; color: #1d4ed8; border: 1px solid #93c5fd; cursor: help; }}

    .page-footer {{
      text-align: center;
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--border-green);
      border-top: 1px solid #c9decb;
      margin-top: 14px;
      padding-top: 6px;
    }}

    /* Single-Page Mode */
    body.single-page-mode section.book-page {{ display: none; }}
    body.single-page-mode section.book-page.active-single {{ display: block; }}

    /* Search & Topic Jump Highlights */
    .search-hit {{
      background-color: #fef08a !important;
      color: #854d0e !important;
      border-radius: 3px;
      box-shadow: 0 0 0 2px #fef08a;
    }}
    .search-hit-active {{
      background-color: #86efac !important;
      color: #064e3b !important;
      box-shadow: 0 0 0 3px #10b981 !important;
    }}
    .topic-jump-highlight {{
      background-color: #ffedd5 !important;
      outline: 3px solid var(--accent);
      border-radius: 4px;
      transition: background-color 0.4s;
    }}

    /* Book-specific popover surface tint (base styles in assets/site.css) */
    .ayah-popover {{
      background: #fffdfa;
      border: 1.5px solid var(--primary);
      {popover_dir_css}
    }}

    @media print {{
      .controls-bar, .book-notice {{ display: none !important; }}
      body {{ background: #fff; padding: 0; }}
      section.book-page {{ box-shadow: none; break-after: page; margin: 0 auto 12px; }}
    }}
  </style>
</head>
<body>

  <nav class="global-nav" aria-label="{nav_aria}">
    <div class="global-nav-container">
      <a class="nav-brand-title" href="{nav_brand_href}">{nav_brand_text}</a>
      <div class="nav-center-menu" id="navCenterMenu">
{nav_links_html}
      </div>
      <button type="button" class="nav-mobile-toggle" id="navMobileToggle" aria-label="{mobile_toggle_aria}" aria-expanded="false">☰</button>
    </div>
  </nav>
  <h1 class="sr-only">{h1_text}</h1>

  <div class="controls-bar">
    <div class="controls-inner">
      <div class="nav-controls">
        <select id="babSelect" class="nav-select" aria-label="{bab_aria}">
          {''.join(bab_options)}
        </select>
        <button type="button" class="nav-btn" id="prevBtn">{prev_btn_text}</button>
        <select id="pageSelect" class="nav-select" aria-label="{page_aria}">
          {''.join(page_options)}
        </select>
        <button type="button" class="nav-btn" id="nextBtn">{next_btn_text}</button>
        <button type="button" class="nav-btn primary" id="modeBtn">{mode_single_text}</button>
      </div>
      <div class="nav-controls">
        <div class="search-box">
          <input type="search" id="filterInput" class="nav-input" aria-label="{filter_aria}" placeholder="{filter_placeholder}" />
          <span id="searchCounter" class="search-counter"></span>
          <button type="button" class="nav-btn-icon" id="prevMatchBtn" title="{prev_match_title}">▲</button>
          <button type="button" class="nav-btn-icon" id="nextMatchBtn" title="{next_match_title}">▼</button>
          <button type="button" class="nav-btn-icon" id="clearSearchBtn" title="{clear_search_title}">✕</button>
        </div>
      </div>
    </div>
  </div>

  <div class="book-container">
    <div class="book-notice">
{notice_html}
    </div>

    <main id="bookPages" dir="rtl">
      {''.join(sections_html)}
    </main>
  </div>

  <!-- Floating Ayah & Cross-Topic Popover -->
  <div id="ayahPopover" class="ayah-popover" role="dialog" aria-labelledby="popoverTitle">
    <div class="popover-header" id="popoverHeader">
      <span id="popoverTitle">{popover_init_title}</span>
      <button type="button" class="popover-close" id="popoverCloseBtn" aria-label="{popover_close_aria}">✕</button>
    </div>
    <div class="popover-body" id="popoverBody" aria-live="polite">
      {popover_init_loading}
    </div>
  </div>

  <script src="assets/quran-meta.js"></script>
  <script>
    const MUJAM_SURAH_NAMES_AR = {surah_names_js};
    const MUJAM_SURAH_MAX_AYAHS = {surah_counts_js};
    const MUJAM_TOPICS_META = {topics_meta_js};
    const MUJAM_AYAH_TOPICS = {ayah_topics_js};
    const UI = {js_ui};

    (function () {{
      const sections = Array.from(document.querySelectorAll('section.book-page'));
      const pageSelect = document.getElementById('pageSelect');
      const babSelect = document.getElementById('babSelect');
      const modeBtn = document.getElementById('modeBtn');
      const popover = document.getElementById('ayahPopover');
      const popoverHeader = document.getElementById('popoverHeader');
      const popoverTitle = document.getElementById('popoverTitle');
      const popoverBody = document.getElementById('popoverBody');

      let isSingleMode = false;
      let currentIdx = 0;
      let quranCache = null;
      let quranPromise = null;
      let activeRef = null;
      let hoverTimer = null;

      function esc(str) {{
        return String(str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
      }}

      function loadQuranText() {{
        if (quranCache) return Promise.resolve(quranCache);
        if (quranPromise) return quranPromise;
        const urls = ['data/quran_text_hafs.json', '/data/quran_text_hafs.json'];
        const tryFetch = (i) => {{
          if (i >= urls.length) return Promise.reject(new Error('Not found'));
          return fetch(urls[i]).then(r => {{
            if (!r.ok) return tryFetch(i + 1);
            return r.json();
          }}).catch(() => tryFetch(i + 1));
        }};
        quranPromise = tryFetch(0)
          .then(d => {{ quranCache = d.ayahs || {{}}; return quranCache; }})
          .catch(() => {{ quranPromise = null; return null; }});
        return quranPromise;
      }}
      function shouldDeferPreload() {{
        if (isTouchHoverDisabled()) return true;
        const conn = navigator && (navigator.connection || navigator.mozConnection || navigator.webkitConnection);
        return Boolean(conn && conn.saveData);
      }}
      window.addEventListener('load', () => {{
        if (!shouldDeferPreload()) setTimeout(loadQuranText, 400);
      }});

      function jumpToPage(pageNum, highlight) {{
        const target = document.querySelector(`section.book-page[data-page="${{pageNum}}"]`);
        if (!target) return;
        currentIdx = sections.indexOf(target);
        pageSelect.value = String(pageNum);
        if (isSingleMode) {{
          sections.forEach(s => s.classList.remove('active-single'));
          target.classList.add('active-single');
          window.scrollTo({{ top: 0, behavior: 'smooth' }});
        }} else {{
          target.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
          if (highlight) {{
            target.classList.add('highlight-page');
            setTimeout(() => target.classList.remove('highlight-page'), 1300);
          }}
        }}
      }}

      function goToTopicById(tid) {{
        const el = document.getElementById(tid) || document.querySelector(`[data-tid="${{tid}}"]`);
        if (!el) return;
        const sec = el.closest('section.book-page');
        if (sec && isSingleMode) {{
          sections.forEach(s => s.classList.remove('active-single'));
          sec.classList.add('active-single');
          currentIdx = sections.indexOf(sec);
          pageSelect.value = sec.getAttribute('data-page');
        }}
        hidePopover();
        el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
        el.classList.add('topic-jump-highlight');
        setTimeout(() => el.classList.remove('topic-jump-highlight'), 2200);
      }}
      window.goToTopicById = goToTopicById;

      pageSelect.addEventListener('change', () => jumpToPage(pageSelect.value, true));
      babSelect.addEventListener('change', () => {{
        const v = babSelect.value;
        if (!v) return;
        if (v === 'page-2') jumpToPage(2, true);
        else goToTopicById(v);
      }});
      document.getElementById('prevBtn').addEventListener('click', () => {{
        if (currentIdx > 0) jumpToPage(sections[currentIdx - 1].getAttribute('data-page'), true);
      }});
      document.getElementById('nextBtn').addEventListener('click', () => {{
        if (currentIdx < sections.length - 1) jumpToPage(sections[currentIdx + 1].getAttribute('data-page'), true);
      }});
      modeBtn.addEventListener('click', () => {{
        isSingleMode = !isSingleMode;
        document.body.classList.toggle('single-page-mode', isSingleMode);
        modeBtn.textContent = isSingleMode ? UI.modeAll : UI.modeSingle;
        if (isSingleMode) {{
          sections.forEach((s, i) => s.classList.toggle('active-single', i === currentIdx));
          window.scrollTo({{ top: 0, behavior: 'smooth' }});
        }} else {{
          sections.forEach(s => s.classList.remove('active-single'));
          sections[currentIdx].scrollIntoView({{ behavior: 'smooth' }});
        }}
      }});

      /* Popover positioning, bottom-sheet mode (<=640px), swipe-down & focus management */
      let popoverBackdrop = null;
      let sheetSwipeBound = false;
      function isSheetMode() {{ return window.innerWidth <= 640; }}
      function isTouchHoverDisabled() {{
        return isSheetMode() || (window.matchMedia && window.matchMedia('(hover: none)').matches);
      }}
      function ensureSheetChrome() {{
        if (!popoverBackdrop) {{
          popoverBackdrop = document.createElement('div');
          popoverBackdrop.className = 'popover-backdrop';
          popoverBackdrop.setAttribute('aria-hidden', 'true');
          popoverBackdrop.addEventListener('click', () => hidePopover(true));
          document.body.appendChild(popoverBackdrop);
        }}
        if (!popover.querySelector('.popover-sheet-handle')) {{
          const handle = document.createElement('div');
          handle.className = 'popover-sheet-handle';
          handle.setAttribute('aria-hidden', 'true');
          popover.insertBefore(handle, popover.firstChild);
        }}
        if (!sheetSwipeBound) {{
          sheetSwipeBound = true;
          let startY = 0, deltaY = 0, dragging = false;
          popover.addEventListener('touchstart', (e) => {{
            if (!popover.classList.contains('is-sheet') || !e.touches || e.touches.length !== 1) return;
            if (!e.target.closest('.popover-sheet-handle, .popover-header')) return;
            startY = e.touches[0].clientY; deltaY = 0; dragging = true;
            popover.style.transition = 'none';
          }}, {{ passive: true }});
          popover.addEventListener('touchmove', (e) => {{
            if (!dragging || !e.touches || e.touches.length !== 1) return;
            deltaY = Math.max(0, e.touches[0].clientY - startY);
            popover.style.transform = `translateY(${{deltaY}}px)`;
            if (deltaY > 8) e.preventDefault();
          }}, {{ passive: false }});
          const endDrag = () => {{
            if (!dragging) return;
            dragging = false;
            popover.style.transition = 'transform 0.2s ease';
            if (deltaY > 70) {{
              popover.style.transform = ''; popover.style.transition = '';
              hidePopover(true);
            }} else {{
              popover.style.transform = '';
              setTimeout(() => {{ popover.style.transition = ''; }}, 220);
            }}
          }};
          popover.addEventListener('touchend', endDrag, {{ passive: true }});
          popover.addEventListener('touchcancel', endDrag, {{ passive: true }});
        }}
      }}

      function positionPopover(el) {{
        ensureSheetChrome();
        if (isSheetMode()) {{
          popover.classList.add('is-sheet');
          popover.setAttribute('aria-modal', 'true');
          popover.style.left = '';
          popover.style.top = '';
          popover.style.display = 'flex';
          if (popoverBackdrop) popoverBackdrop.classList.add('is-open');
          document.body.classList.add('popover-sheet-open');
          return;
        }}
        popover.classList.remove('is-sheet');
        popover.removeAttribute('aria-modal');
        popover.style.transform = '';
        if (popoverBackdrop) popoverBackdrop.classList.remove('is-open');
        document.body.classList.remove('popover-sheet-open');
        const rect = el.getBoundingClientRect();
        const sx = window.pageXOffset || document.documentElement.scrollLeft;
        const sy = window.pageYOffset || document.documentElement.scrollTop;
        const margin = 14;
        const pw = popover.offsetWidth || 420;
        const ph = popover.offsetHeight || 180;
        let left = rect.left + sx - 120;
        const maxLeft = Math.max(margin, sx + window.innerWidth - pw - margin);
        if (left < sx + margin) left = sx + margin;
        if (left > maxLeft) left = maxLeft;
        const spaceBelow = window.innerHeight - rect.bottom - 12;
        const spaceAbove = rect.top - 110;
        let top = rect.bottom + sy + 8;
        if (spaceBelow < ph && spaceAbove > spaceBelow) {{
          top = Math.max(sy + 72, rect.top + sy - ph - 8);
        }}
        popover.style.left = left + 'px';
        popover.style.top = top + 'px';
      }}

      function buildTagsHtml(s, from, to, currentTid) {{
        const seen = new Set();
        const tids = [];
        const limitTo = Math.min(to, from + 10);
        for (let a = from; a <= limitTo; a++) {{
          const list = MUJAM_AYAH_TOPICS[`${{s}}:${{a}}`] || [];
          for (const tid of list) {{
            if (!seen.has(tid)) {{ seen.add(tid); tids.push(tid); }}
          }}
        }}
        if (!tids.length) return '';
        const chips = tids.slice(0, 12).map(tid => {{
          const info = MUJAM_TOPICS_META[tid] || [tid, '', ''];
          const isCur = tid === currentTid;
          const label = info[0] + (info[1] ? ` (${{UI.pagePrefix}}${{info[1]}})` : '');
          const tip = info[2] ? `${{info[2]}} ◂ ${{info[0]}}` : info[0];
          const badge = UI.bookBadge ? `<span class="popover-book-badge">${{esc(UI.bookBadge)}}</span>` : '';
          return `<button type="button" class="popover-tag-chip ${{isCur ? 'popover-tag-current' : ''}}" data-jump-tid="${{tid}}" title="${{esc(tip)}}">${{badge}}<span dir="rtl">${{esc(label)}}</span></button>`;
        }}).join('');
        const extra = tids.length > 12 ? `<span class="popover-tag-chip" style="background:#f1f5f9;color:#475569;border-color:#cbd5e1;cursor:default;">+${{tids.length - 12}}${{UI.moreSuffix}}</span>` : '';
        const statsLink = `<div style="margin-top:7px;font-size:0.78rem;"><a href="${{UI.statsUrl}}?ayah=${{s}}:${{from}}" style="color:#0f5c43;font-weight:700;text-decoration:none;">${{UI.statsLinkLabel}}</a></div>`;
        return `<div class="popover-tags-section"><div class="popover-tags-header">${{UI.tagsHeaderPrefix}} (${{tids.length}})</div><div class="popover-tags-list">${{chips}}${{extra}}</div>${{statsLink}}</div>`;
      }}

      function getSurahName(s) {{
        if (UI.isEn && typeof SURAH_NAMES_EN !== 'undefined' && SURAH_NAMES_EN[s]) return SURAH_NAMES_EN[s];
        return MUJAM_SURAH_NAMES_AR[String(s)] || UI.unknownSurah;
      }}

      function showPopover(el, moveFocus) {{
        const shouldFocus = Boolean(moveFocus || isSheetMode());
        if (activeRef && activeRef !== el) activeRef.classList.remove('active-ayah');
        activeRef = el;
        el.classList.add('active-ayah');
        const s = Number(el.dataset.s);
        const from = Number(el.dataset.from);
        const to = Number(el.dataset.to);
        const currentTid = el.dataset.tid || '';
        const isErr = el.dataset.erratum === '1';
        const errNote = el.dataset.erratumNote || '';
        const suggested = el.dataset.suggested || '';
        const sName = getSurahName(s);
        const maxA = MUJAM_SURAH_MAX_AYAHS[String(s)] || 0;

        popoverHeader.classList.toggle('is-erratum', isErr);
        if (UI.isEn) {{
          popoverTitle.textContent = from === to
            ? `Surah ${{sName}} (${{s}}) — Ayah ${{from}}`
            : `Surah ${{sName}} (${{s}}) — Ayahs ${{from}} to ${{to}}`;
        }} else {{
          popoverTitle.textContent = from === to
            ? `سورة ${{sName}} (${{s}}) — الآية ${{from}}`
            : `سورة ${{sName}} (${{s}}) — الآيات ${{from}} إلى ${{to}}`;
        }}
        popoverBody.innerHTML = UI.loadingText;
        popover.style.display = isSheetMode() ? 'flex' : 'block';
        positionPopover(el);
        if (shouldFocus) {{
          const closeBtn = document.getElementById('popoverCloseBtn');
          if (closeBtn) {{ try {{ closeBtn.focus({{ preventScroll: true }}); }} catch (_) {{ closeBtn.focus(); }} }}
        }}

        loadQuranText().then(ayahs => {{
          if (activeRef !== el) return;
          let htmlOut = '';
          if (isErr) {{
            htmlOut += `<div class="popover-alert"><strong>${{UI.erratumTitle}}</strong> <span dir="rtl">${{esc(errNote)}}</span>${{suggested ? `<br><strong>${{UI.suggestedLabel}}</strong> <code dir="ltr">${{esc(suggested)}}</code>` : ''}} &nbsp;<a href="reports/mujam_errata.html#err-${{esc(currentTid)}}" style="color:#0f5c43;font-weight:700;">${{UI.erratumLinkLabel}}</a></div>`;
          }}
          if (s >= 1 && s <= 114 && from >= 1 && to <= maxA && from <= to) {{
            if (ayahs) {{
              const maxShow = Math.min(to, from + 7);
              for (let a = from; a <= maxShow; a++) {{
                const txt = ayahs[`${{s}}:${{a}}`];
                if (txt) {{
                  htmlOut += `<div class="popover-ayah-item"><span class="popover-ayah-badge">(${{a}})</span> ﴿${{esc(txt)}}﴾</div>`;
                }}
              }}
              if (to > maxShow) {{
                htmlOut += `<div class="popover-alert" style="margin-top:6px;">${{UI.rangeTruncPrefix}}${{to - from + 1}}${{UI.rangeTruncSuffix}}</div>`;
              }}
            }} else {{
              htmlOut += `<div class="popover-alert">${{UI.serverRequired}}</div>`;
            }}
            htmlOut += buildTagsHtml(s, from, to, currentTid);
          }} else if (isErr && ayahs && suggested) {{
            // If suggested ref starts with s:a, show its RasmUthmani preview!
            const m = suggested.match(/(\\d+):(\\d+)/);
            if (m && ayahs[`${{m[1]}}:${{m[2]}}`]) {{
              const ss = Number(m[1]), aa = Number(m[2]);
              htmlOut += `<div class="popover-ayah-item"><span class="popover-ayah-badge">${{getSurahName(ss)}} (${{ss}}:${{aa}})</span> ﴿${{esc(ayahs[`${{ss}}:${{aa}}`])}}﴾</div>`;
              htmlOut += buildTagsHtml(ss, aa, aa, currentTid);
            }}
          }}
          popoverBody.innerHTML = htmlOut || `<div class="popover-alert">${{UI.noText}}</div>`;
          positionPopover(el);
        }});
      }}

      function hidePopover(restoreFocus) {{
        const wasSheet = popover.classList.contains('is-sheet');
        const prevRef = activeRef;
        popover.style.display = 'none';
        popover.style.transform = '';
        popover.classList.remove('is-sheet');
        popover.removeAttribute('aria-modal');
        if (popoverBackdrop) popoverBackdrop.classList.remove('is-open');
        document.body.classList.remove('popover-sheet-open');
        if (activeRef) {{ activeRef.classList.remove('active-ayah'); activeRef = null; }}
        if ((restoreFocus || wasSheet) && prevRef && typeof prevRef.focus === 'function') {{
          try {{ prevRef.focus({{ preventScroll: true }}); }} catch (_) {{ prevRef.focus(); }}
        }}
      }}
      document.getElementById('popoverCloseBtn').addEventListener('click', () => hidePopover(true));
      popoverBody.addEventListener('click', (e) => {{
        const chip = e.target.closest('[data-jump-tid]');
        if (chip) goToTopicById(chip.dataset.jumpTid);
      }});

      document.querySelectorAll('.a-ref').forEach(el => {{
        el.tabIndex = 0;
        el.setAttribute('role', 'button');
        el.addEventListener('mouseenter', () => {{
          if (isTouchHoverDisabled()) return;
          clearTimeout(hoverTimer);
          hoverTimer = setTimeout(() => showPopover(el, false), 180);
        }});
        el.addEventListener('mouseleave', () => {{ clearTimeout(hoverTimer); }});
        el.addEventListener('click', (e) => {{
          e.stopPropagation();
          clearTimeout(hoverTimer);
          showPopover(el, false);
        }});
        el.addEventListener('keydown', (e) => {{
          if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); showPopover(el, true); }}
        }});
      }});
      document.addEventListener('click', (e) => {{
        if (!popover.contains(e.target) && !e.target.closest('.a-ref')) hidePopover(false);
      }});
      document.addEventListener('keydown', (e) => {{
        if (e.key === 'Escape' && activeRef) {{ hidePopover(true); return; }}
        if (e.key === 'Tab' && popover.classList.contains('is-sheet') && popover.style.display !== 'none') {{
          const focusables = Array.from(popover.querySelectorAll('button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])')).filter(n => n.offsetParent !== null);
          if (focusables.length) {{
            const first = focusables[0], last = focusables[focusables.length - 1];
            if (e.shiftKey && document.activeElement === first) {{ e.preventDefault(); last.focus(); }}
            else if (!e.shiftKey && document.activeElement === last) {{ e.preventDefault(); first.focus(); }}
          }}
        }}
      }});
      window.addEventListener('resize', () => {{
        if (activeRef && popover.style.display !== 'none') positionPopover(activeRef);
      }});

      /* Normalized Arabic + Surah:Ayah Search (matching Book 1 book.js) */
      function norm(str) {{
        return String(str || '')
          .replace(/[\\u064B-\\u065F\\u0670]/g, '')
          .replace(/[أإآٱ]/g, 'ا')
          .replace(/ة/g, 'ه')
          .replace(/ى/g, 'ي')
          .replace(/[٠-٩]/g, d => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))
          .replace(/[:،,()؛;?!«»"'\\.]/g, ' ')
          .replace(/[\\s\\-_ـ]+/g, ' ')
          .trim().toLowerCase();
      }}

      const filterInput = document.getElementById('filterInput');
      const searchCounter = document.getElementById('searchCounter');
      const searchableEls = Array.from(document.querySelectorAll('section.book-page .title, section.book-page .section, section.book-page .sub, section.book-page .sub-head, section.book-page h3, section.book-page .a-ref'));
      let matches = [];
      let matchIdx = -1;

      function clearSearch() {{
        matches.forEach(el => el.classList.remove('search-hit', 'search-hit-active'));
        matches = [];
        matchIdx = -1;
        searchCounter.textContent = '';
      }}

      function focusMatch(idx) {{
        if (!matches.length) return;
        matches.forEach(el => el.classList.remove('search-hit-active'));
        matchIdx = (idx + matches.length) % matches.length;
        const el = matches[matchIdx];
        el.classList.add('search-hit-active');
        const sec = el.closest('section.book-page');
        if (sec && isSingleMode) {{
          sections.forEach(s => s.classList.remove('active-single'));
          sec.classList.add('active-single');
          currentIdx = sections.indexOf(sec);
          pageSelect.value = sec.getAttribute('data-page');
        }}
        el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
        searchCounter.textContent = `${{matchIdx + 1}} / ${{matches.length}}`;
      }}

      function runSearch() {{
        clearSearch();
        const raw = filterInput.value.trim();
        if (!raw) return;
        const refMatch = raw.match(/^(\\d+)\\s*[:/]\\s*(\\d+)$/);
        if (refMatch) {{
          const s = Number(refMatch[1]), a = Number(refMatch[2]);
          matches = Array.from(document.querySelectorAll(`.a-ref[data-s="${{s}}"]`)).filter(el => {{
            return a >= Number(el.dataset.from) && a <= Number(el.dataset.to);
          }});
        }} else {{
          const q = norm(raw);
          if (!q) return;
          matches = searchableEls.filter(el => {{
            if (el.classList.contains('a-ref')) return false;
            return norm(el.textContent).includes(q);
          }});
        }}
        matches.forEach(el => el.classList.add('search-hit'));
        if (matches.length) focusMatch(0);
        else searchCounter.textContent = '0';
      }}

      let searchTimer = null;
      filterInput.addEventListener('input', () => {{
        clearTimeout(searchTimer);
        searchTimer = setTimeout(runSearch, 200);
      }});
      filterInput.addEventListener('keydown', (e) => {{
        if (e.key === 'Enter') {{ e.preventDefault(); if (matches.length) focusMatch(matchIdx + 1); else runSearch(); }}
      }});
      document.getElementById('nextMatchBtn').addEventListener('click', () => focusMatch(matchIdx + 1));
      document.getElementById('prevMatchBtn').addEventListener('click', () => focusMatch(matchIdx - 1));
      document.getElementById('clearSearchBtn').addEventListener('click', () => {{ filterInput.value = ''; clearSearch(); }});

      /* Mobile nav toggle */
      const navToggle = document.getElementById('navMobileToggle');
      const navMenu = document.getElementById('navCenterMenu');
      if (navToggle && navMenu) {{
        navToggle.addEventListener('click', () => {{
          const open = navMenu.classList.toggle('open');
          navToggle.setAttribute('aria-expanded', String(open));
          navToggle.textContent = open ? '✕' : '☰';
        }});
      }}

      /* Resolve deep link target synchronously so single-page mobile mode opens directly on the target page */
      const urlParams = new URLSearchParams(window.location.search);
      const paramTid = urlParams.get('tid');
      const paramPage = urlParams.get('page');
      if (paramPage) {{
        const targetSec = document.querySelector(`section.book-page[data-page="${{paramPage}}"]`);
        if (targetSec) {{
          currentIdx = sections.indexOf(targetSec);
          pageSelect.value = String(paramPage);
        }}
      }}
      /* Phase 4b: Single-page mode by default on phones (<=600px) + mobile bottom bar */
      if (window.innerWidth <= 600 && !isSingleMode && sections.length) {{
        isSingleMode = true;
        document.body.classList.add('single-page-mode');
        sections.forEach((s, i) => s.classList.toggle('active-single', i === currentIdx));
        modeBtn.textContent = UI.modeAll;
      }}
      if (!document.querySelector('.mobile-book-bar')) {{
        const bar = document.createElement('nav');
        bar.className = 'mobile-book-bar';
        bar.setAttribute('aria-label', UI.isEn ? 'Quick mobile book actions' : 'اختصارات تصفح الكتاب');
        const expHref = UI.isEn ? 'index_en.html#interactive-explorer' : 'index.html#interactive-explorer';
        bar.innerHTML = UI.isEn
          ? `<button type="button" class="mobile-book-bar-btn" data-mbb="pages"><span class="mbb-ico">📄</span><span>Pages</span></button>
             <button type="button" class="mobile-book-bar-btn" data-mbb="search"><span class="mbb-ico">🔍</span><span>Search</span></button>
             <a class="mobile-book-bar-btn" href="${{expHref}}"><span class="mbb-ico">🧭</span><span>Explorer</span></a>
             <button type="button" class="mobile-book-bar-btn" data-mbb="more"><span class="mbb-ico">☰</span><span>More</span></button>`
          : `<button type="button" class="mobile-book-bar-btn" data-mbb="pages"><span class="mbb-ico">📄</span><span>الصفحات</span></button>
             <button type="button" class="mobile-book-bar-btn" data-mbb="search"><span class="mbb-ico">🔍</span><span>بحث</span></button>
             <a class="mobile-book-bar-btn" href="${{expHref}}"><span class="mbb-ico">🧭</span><span>المستعرض</span></a>
             <button type="button" class="mobile-book-bar-btn" data-mbb="more"><span class="mbb-ico">☰</span><span>المزيد</span></button>`;
        bar.addEventListener('click', (e) => {{
          const btn = e.target.closest('[data-mbb]');
          if (!btn) return;
          const act = btn.getAttribute('data-mbb');
          if (act === 'pages') {{
            modeBtn.click();
            btn.classList.toggle('active', !isSingleMode);
          }} else if (act === 'search') {{
            const ctrl = document.querySelector('.controls-bar');
            if (ctrl) {{
              const open = ctrl.classList.toggle('mobile-search-open');
              btn.classList.toggle('active', open);
              if (open && filterInput) filterInput.focus();
            }}
          }} else if (act === 'more') {{
            if (navToggle) navToggle.click();
          }}
        }});
        document.body.appendChild(bar);
      }}

      if (paramTid) {{
        setTimeout(() => goToTopicById(paramTid), 120);
      }} else if (paramPage && !isSingleMode) {{
        setTimeout(() => jumpToPage(paramPage, true), 120);
      }}
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    doc = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    md_text = build_markdown(doc)
    OUT_MD.write_text(md_text, encoding="utf-8")
    html_text = build_html(doc, lang="ar")
    OUT_HTML.write_text(html_text, encoding="utf-8")
    html_en_text = build_html(doc, lang="en")
    OUT_HTML_EN.write_text(html_en_text, encoding="utf-8")
    print(f"Wrote {OUT_MD} ({OUT_MD.stat().st_size:,} bytes)")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    print(f"Wrote {OUT_HTML_EN} ({OUT_HTML_EN.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
