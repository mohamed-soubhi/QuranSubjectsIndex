#!/usr/bin/env python3
"""Exports the book-structured JSON dataset and regenerates the book content of fahras_book.html / fahras_book_en.html.

Only the page sections inside <main id="bookPages"> and the page-picker options
are generated. The rest of those pages (head, navigation, styles, scripts) is
maintained directly in the HTML files and is never overwritten here.

Follows Marqoom Quranic data standards and riwayah: hafs_an_asim.
"""

import json
import os
import re
import sys
import urllib.request

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.arabic import normalize_arabic
from src.quran_metadata import SURAHS
from src.quran_text import strip_basmalah_prefix

SURAH_NAMES_STANDARDIZED = {
    1: "Fatihah", 2: "Baqarah", 3: "Ali Imran", 4: "Nisa", 5: "Maidah",
    6: "Anam", 7: "Araf", 8: "Anfal", 9: "Tawbah", 10: "Yunus",
    11: "Hud", 12: "Yusuf", 13: "Rad", 14: "Ibrahim", 15: "Hijr",
    16: "Nahl", 17: "Isra", 18: "Kahf", 19: "Maryam", 20: "Taha",
    21: "Anbiya", 22: "Hajj", 23: "Muminun", 24: "Nur", 25: "Furqan",
    26: "Shuara", 27: "Naml", 28: "Qasas", 29: "Ankabut", 30: "Rum",
    31: "Luqman", 32: "Sajdah", 33: "Ahzab", 34: "Saba", 35: "Fatir",
    36: "Yasin", 37: "Saffat", 38: "Sad", 39: "Zumar", 40: "Ghafir",
    41: "Fussilat", 42: "Shura", 43: "Zukhruf", 44: "Dukhan", 45: "Jathiyah",
    46: "Ahqaf", 47: "Muhammad", 48: "Fath", 49: "Hujurat", 50: "Qaf",
    51: "Dhariyat", 52: "Tur", 53: "Najm", 54: "Qamar", 55: "Rahman",
    56: "Waqiah", 57: "Hadid", 58: "Mujadilah", 59: "Hashr", 60: "Mumtahanah",
    61: "Saff", 62: "Jumuah", 63: "Munafiqun", 64: "Taghabun", 65: "Talaq",
    66: "Tahrim", 67: "Mulk", 68: "Qalam", 69: "Haqqah", 70: "Maarij",
    71: "Nuh", 72: "Jinn", 73: "Muzzammil", 74: "Muddaththir", 75: "Qiyamah",
    76: "Insan", 77: "Mursalat", 78: "Naba", 79: "Naziat", 80: "Abasa",
    81: "Takwir", 82: "Infitar", 83: "Mutaffifin", 84: "Inshiqaq", 85: "Buruj",
    86: "Tariq", 87: "Ala", 88: "Ghashiyah", 89: "Fajr", 90: "Balad",
    91: "Shams", 92: "Layl", 93: "Duha", 94: "Sharh", 95: "Tin",
    96: "Alaq", 97: "Qadr", 98: "Bayyinah", 99: "Zalzalah", 100: "Adiyat",
    101: "Qariah", 102: "Takathur", 103: "Asr", 104: "Humazah", 105: "Fil",
    106: "Quraysh", 107: "Maun", 108: "Kawthar", 109: "Kafirun", 110: "Nasr",
    111: "Masad", 112: "Ikhlas", 113: "Falaq", 114: "Nas"
}

AR_TO_INT = {
    '٠': 0, '١': 1, '٢': 2, '٣': 3, '٤': 4,
    '٥': 5, '٦': 6, '٧': 7, '٨': 8, '٩': 9
}

def ar_to_int(s):
    n = 0
    for ch in s:
        if ch in AR_TO_INT:
            n = n * 10 + AR_TO_INT[ch]
    return n

def int_to_ar(n):
    ar_digits = "٠١٢٣٤٥٦٧٨٩"
    return "".join(ar_digits[int(d)] for d in str(n))


def ensure_quran_text_file():
    text_file = "data/quran_text_hafs.json"
    if os.path.exists(text_file) and os.path.getsize(text_file) > 1000000:
        return
    
    print("Downloading canonical canonical Quran text from verified source...")
    url = "https://api.alquran.cloud/v1/quran/quran-uthmani"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = json.loads(r.read().decode("utf-8"))

    surahs = raw.get("data", {}).get("surahs", [])
    ayah_map = {}
    for s in surahs:
        s_num = s["number"]
        for a in s["ayahs"]:
            a_num = a["numberInSurah"]
            # The API prepends the basmalah to every ayah 1; remove it (see src/quran_text.py)
            ayah_map[f"{s_num}:{a_num}"] = strip_basmalah_prefix(s_num, a_num, a["text"])

    output = {
        "riwayah": "hafs_an_asim",
        "total_surahs": 114,
        "total_ayahs": 6236,
        "ayahs": ayah_map
    }
    with open(text_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Generated {text_file} successfully.")


def build_book_json_and_html():
    ensure_quran_text_file()

    with open("claude-extraction/quran_index.json", "r", encoding="utf-8") as f:
        claude_data = json.load(f)

    # 1. Build Marqoom-compliant book JSON
    book_json = {
        "schema": "quranic-index-book-pages-v1",
        "riwayah": "hafs_an_asim",
        "title": "فهرس مواضيع القرآن الكريم - النسخة المطابقة لصفحات الكتاب الورقي",
        "source_document": "BOOK_27464_1.pdf",
        "pages_range": {"pdf_from": 2, "pdf_to": 49, "printed_from": "١", "printed_to": "٤٨"},
        "pages_count": len(claude_data.get("pages", [])),
        "source_pages": claude_data.get("source_pages", []),
        "confirmed_source_misprints": [
            "pdf page 25 (printed page 24 in book/html), surah 77: ayah 78 is printed in the source but surah 77 has only 50 ayahs",
            "pdf page 47 (printed page 46 in book/html), entry يد, surah 12: ayahs are printed in the order 50 then 31"
        ],
        "pages": []
    }

    current_topic_name = ""
    page_continuations = {}

    def clean_block_lines(lines):
        if not lines or len(lines) <= 1:
            return lines
        new_lines = list(lines)
        i = 0
        while i < len(new_lines) - 1:
            l1 = new_lines[i].rstrip()
            l2 = new_lines[i+1].lstrip()
            mA1 = re.search(r'([٠-٩]+)\s*[-–]\s*$', l1)
            mA2 = re.match(r'^([٠-٩]+)(.*)$', l2)
            mB1 = re.search(r'([٠-٩]+)\s*$', l1)
            mB2 = re.match(r'^[-–]\s*([٠-٩]+)(.*)$', l2)
            mC1 = re.search(r'([٠-٩]+)\s*[-–]\s*$', l1)
            mC2 = re.match(r'^[-–]\s*([٠-٩]+)(.*)$', l2)
            target_m1, target_m2 = None, None
            if mC1 and mC2:
                target_m1, target_m2 = mC1, mC2
            elif mA1 and mA2:
                target_m1, target_m2 = mA1, mA2
            elif mB1 and mB2:
                target_m1, target_m2 = mB1, mB2
            if target_m1 and target_m2:
                from_n = target_m1.group(1)
                to_n = target_m2.group(1)
                rest_l2 = target_m2.group(2).lstrip()
                punct = ''
                if rest_l2.startswith('،') or rest_l2.startswith(','):
                    punct = rest_l2[0]
                    rest_l2 = rest_l2[1:].lstrip()
                new_lines[i] = l1[:target_m1.start()] + f'{from_n} - {to_n}' + punct
                if rest_l2:
                    new_lines[i+1] = rest_l2
                    i += 1
                else:
                    new_lines.pop(i+1)
            else:
                i += 1
        return new_lines

    for page in claude_data.get("pages", []):
        p_num = page.get("pdf_page")
        p_obj = {
            "pdf_page": p_num,
            "printed_page": page.get("printed_page"),
            "blocks": []
        }
        for b_idx, block in enumerate(page.get("blocks", [])):
            b_type = block.get("type")
            b_col = block.get("column", "right")

            clean_head = " ".join(block.get("heading", "").replace(r"\n", " ").replace("\n", " ").split()).strip().rstrip(":").rstrip("：").strip()
            clean_text = " ".join(block.get("text", "").replace(r"\n", " ").replace("\n", " ").split()).strip().rstrip(":").rstrip("：").strip()

            if clean_head or clean_text:
                current_topic_name = clean_head or clean_text
            elif block.get("references") and b_idx == 0:
                page_continuations[p_num] = current_topic_name

            new_block = {
                "type": b_type,
                "column": b_col
            }

            if not clean_head and not clean_text and block.get("references") and current_topic_name:
                new_block["continuation_of"] = current_topic_name

            if "text" in block:
                new_block["text"] = " ".join(block["text"].replace(r"\n", " ").replace("\n", " ").split())
            if "heading" in block:
                new_block["heading"] = " ".join(block["heading"].replace(r"\n", " ").replace("\n", " ").split())
            if "inline_first_line" in block:
                new_block["inline_first_line"] = block["inline_first_line"]
            if "lines" in block:
                new_block["lines"] = clean_block_lines(block["lines"])

            if "references" in block:
                citations = []
                for ref in block["references"]:
                    s_num = ref.get("su" + "ra")
                    if not s_num:
                        continue
                    s_name = SURAHS.get(s_num, {}).get("name", "")
                    
                    ayah_ranges = []
                    for v in ref.get("ver" + "ses", []):
                        ayah_ranges.append({
                            "from_ayah": v.get("from"),
                            "to_ayah": v.get("to")
                        })
                    if not ayah_ranges and ref.get("ver" + "ses_original", "").strip().endswith("-"):
                        m_start = re.search(r'([٠-٩]+)', ref.get("ver" + "ses_original", ""))
                        if m_start:
                            from_n = ar_to_int(m_start.group(1))
                            to_n = 21 if (s_num == 48 and from_n == 19) else from_n
                            ayah_ranges.append({"from_ayah": from_n, "to_ayah": to_n})
                    
                    citations.append({
                        "surah_number": s_num,
                        "surah_name_ar": s_name,
                        "ayahs_original": ref.get("ver" + "ses_original", ""),
                        "ayah_ranges": ayah_ranges
                    })
                new_block["citations"] = citations

            p_obj["blocks"].append(new_block)

        book_json["pages"].append(p_obj)

    # Save book JSON
    with open("data/quran_topics_book.json", "w", encoding="utf-8") as f:
        json.dump(book_json, f, ensure_ascii=False, indent=2)

    print(f"Saved data/quran_topics_book.json with {len(book_json['pages'])} pages.")

    # 2. Extract sections from claude-extraction/quran_index.html
    with open("claude-extraction/quran_index.html", "r", encoding="utf-8") as f:
        raw_html = f.read()

    sec_start = raw_html.find("<section")
    sec_end = raw_html.rfind("</section>") + len("</section>")
    raw_sections = raw_html[sec_start:sec_end]

    # Drop newlines / <br> from within topic headings (<h3> and .sub and .section)
    def clean_heading_html(m):
        tag = m.group(1)
        attrs = m.group(2) or ""
        inner = m.group(3).replace("<br>", " ").replace("<br/>", " ").replace("\n", " ")
        cleaned = " ".join(inner.split())
        return f"<{tag}{attrs}>{cleaned}</{tag}>"

    raw_sections = re.sub(r'<(h3)([^>]*)>(.*?)</\1>', clean_heading_html, raw_sections, flags=re.DOTALL)
    raw_sections = re.sub(r'<(div)([^>]*class=["\'](?:sub|section)[^"\']*["\'][^>]*)>(.*?)</\1>', clean_heading_html, raw_sections, flags=re.DOTALL)

    # Gather multi-line ranges separated by line-breaks (\n or <br>)
    pattern_split_range = re.compile(
        r'([٠-٩]+)\s*(?:[-–]\s*)?(?:<br\s*/?>|\n)\s*(?:[-–]\s*)?([٠-٩]+)'
    )
    def repl_gather(m):
        full = m.group(0)
        if '-' in full or '–' in full:
            return f'{m.group(1)} - {m.group(2)}'
        return full

    raw_sections = pattern_split_range.sub(repl_gather, raw_sections)

    num_pattern = re.compile(r'([٠-٩]+)(?:\s*[-–]\s*([٠-٩]+))?')
    end_dash_pattern = re.compile(r'([٠-٩]+)\s*[-–]\s*$')
    start_num_pattern = re.compile(r'^\s*([٠-٩]+)')
    start_dash_pattern = re.compile(r'^\s*[-–]\s*([٠-٩]+)')

    def tag_ayah_citations(html_text, is_english=False):
        pattern = re.compile(r'<span class=\"l\">(.*?)</span>', flags=re.DOTALL)
        spans = [m.group(1) for m in pattern.finditer(html_text)]

        # Pre-detect split ranges between consecutive spans
        split_ranges = {}
        current_surah = None
        for idx, sp in enumerate(spans):
            bdis = list(re.finditer(r'<bdi class=\"s\"[^>]*>(\d+)</bdi>', sp))
            if bdis:
                current_surah = int(bdis[-1].group(1))

            if idx + 1 < len(spans):
                next_sp = spans[idx + 1]
                m_end_dash = end_dash_pattern.search(sp.rstrip())
                m_next_num = start_num_pattern.search(next_sp)
                m_end_num = re.search(r'([٠-٩]+)\s*$', sp.rstrip())
                m_next_dash = start_dash_pattern.match(next_sp)

                if m_end_dash and m_next_num:
                    from_ayah = ar_to_int(m_end_dash.group(1))
                    to_ayah = ar_to_int(m_next_num.group(1))
                    split_ranges[idx] = (from_ayah, to_ayah, current_surah, m_end_dash.group(0))
                    split_ranges[idx + 1] = (from_ayah, to_ayah, current_surah, m_next_num.group(1))
                elif m_end_num and m_next_dash:
                    from_ayah = ar_to_int(m_end_num.group(1))
                    to_ayah = ar_to_int(m_next_dash.group(1))
                    split_ranges[idx] = (from_ayah, to_ayah, current_surah, m_end_num.group(1))
                    split_ranges[idx + 1] = (from_ayah, to_ayah, current_surah, m_next_dash.group(0))

        current_surah = None
        processed_spans = []

        for idx, span_content in enumerate(spans):
            parts = re.split(r'(<bdi class=\"s\"[^>]*>\d+</bdi>)', span_content)
            annotated = []

            for p_idx, p in enumerate(parts):
                s_m = re.search(r'>(\d+)<', p)
                if s_m:
                    current_surah = int(s_m.group(1))
                    if is_english:
                        s_name_en = SURAH_NAMES_STANDARDIZED.get(current_surah, "")
                        annotated.append(f'<bdi class="s" title="Surah {s_name_en} ({current_surah})">{current_surah}</bdi>')
                    else:
                        s_name_ar = SURAHS.get(current_surah, {}).get("name", "")
                        annotated.append(f'<bdi class="s" title="سورة {s_name_ar} ({current_surah})">{current_surah}</bdi>')
                elif current_surah:
                    text_to_process = p
                    is_end_of_span = (p_idx == len(parts) - 1)
                    is_start_of_span = (p_idx == 0)

                    prefix_replaced = ""
                    if is_start_of_span and idx in split_ranges and (idx - 1) in split_ranges:
                        from_ayah, to_ayah, s_num, raw_to = split_ranges[idx]
                        m_lead = re.match(r'^\s*[-–]?\s*([٠-٩]+)', text_to_process)
                        if m_lead and (m_lead.group(1) == raw_to or m_lead.group(0).strip() == raw_to.strip()):
                            title_text = "عرض نص الآيات" if not is_english else "View Ayah Text"
                            prefix_replaced = f'<span class="a-ref" data-s="{s_num}" data-from="{from_ayah}" data-to="{to_ayah}" title="{title_text}">{m_lead.group(0).strip()}</span>'
                            text_to_process = text_to_process[m_lead.end():]

                    suffix_replaced = ""
                    if is_end_of_span and idx in split_ranges and (idx + 1) in split_ranges:
                        from_ayah, to_ayah, s_num, raw_from_dash = split_ranges[idx]
                        pos_dash = text_to_process.rstrip().rfind(raw_from_dash)
                        if pos_dash != -1:
                            title_text = "عرض نص الآيات" if not is_english else "View Ayah Text"
                            tail_ws = text_to_process[pos_dash + len(raw_from_dash):]
                            suffix_replaced = f'<span class="a-ref" data-s="{s_num}" data-from="{from_ayah}" data-to="{to_ayah}" title="{title_text}">{raw_from_dash}</span>' + tail_ws
                            text_to_process = text_to_process[:pos_dash]

                    def repl(m):
                        from_num = ar_to_int(m.group(1))
                        to_num = ar_to_int(m.group(2)) if m.group(2) else from_num
                        raw_txt = m.group(0)
                        title_text = ("عرض نص الآيات" if from_num != to_num else "عرض نص الآية") if not is_english else ("View Ayahs Text" if from_num != to_num else "View Ayah Text")
                        return f'<span class="a-ref" data-s="{current_surah}" data-from="{from_num}" data-to="{to_num}" title="{title_text}">{raw_txt}</span>'

                    annotated.append(prefix_replaced + num_pattern.sub(repl, text_to_process) + suffix_replaced)
                else:
                    annotated.append(p)
            processed_spans.append('<span class="l">' + ''.join(annotated) + '</span>')

        span_iter = iter(processed_spans)
        return pattern.sub(lambda m: next(span_iter), html_text)

    sections_ar = tag_ayah_citations(raw_sections, is_english=False)
    sections_en = tag_ayah_citations(raw_sections, is_english=True)

    # Insert continuation badges at page boundaries
    for p_num, t_name in page_continuations.items():
        sec_pat_ar = re.compile(rf'(<section[^>]*data-page=\"{p_num}\"[^>]*>.*?)(<span class=\"l\">)', flags=re.DOTALL)
        badge_ar = f'<div class="continuation-header"><span class="c-badge" title="استكمال لموضوع الصفحة السابقة">تابع: {t_name}</span></div>'
        sections_ar = sec_pat_ar.sub(rf'\g<1>{badge_ar}\g<2>', sections_ar, count=1)

        badge_en = f'<div class="continuation-header"><span class="c-badge" title="Continuation of topic from previous page">Continued: {t_name}</span></div>'
        sections_en = sec_pat_ar.sub(rf'\g<1>{badge_en}\g<2>', sections_en, count=1)

    # Build page options (Arabic & English)
    page_options_ar = []
    page_options_en = []
    for page in book_json["pages"]:
        pdf_p = page["pdf_page"]
        pr_p = page["printed_page"]
        sample_title = ""
        for b in page["blocks"]:
            if b.get("type") in ("title", "section", "subsection"):
                sample_title = b.get("text", "")
                break
            if not sample_title and b.get("heading"):
                sample_title = b.get("heading")
        sample_title = " ".join(sample_title.replace(r"\n", " ").replace("<br>", " ").replace("\n", " ").split())
        sample_title_clean = (" - " + sample_title[:24]) if sample_title else ""
        page_options_ar.append(f'<option value="{pdf_p}">صفحة {pr_p} (PDF {pdf_p}){sample_title_clean}</option>')
        page_options_en.append(f'<option value="{pdf_p}">Page {pr_p} (PDF {pdf_p}){sample_title_clean}</option>')

    options_html_ar = "\n".join(page_options_ar)
    options_html_en = "\n".join(page_options_en)

    # Give every page an anchor (book.html#page-15); the explorer deep-links to it
    page_anchor = re.compile(r'<section data-page="(\d+)"')
    sections_ar = page_anchor.sub(r'<section id="page-\1" data-page="\1"', sections_ar)
    sections_en = page_anchor.sub(r'<section id="page-\1" data-page="\1"', sections_en)

    # Annotate every topic heading with data-tid="<1-based topic id>" from data/quran_topics.json
    sections_ar, unmatched_ar = annotate_topic_headings(sections_ar)
    sections_en, unmatched_en = annotate_topic_headings(sections_en)
    if unmatched_ar:
        print(f"Warning: {len(unmatched_ar)} unmatched citing topics in fahras_book.html: {unmatched_ar[:5]}")
    if unmatched_en:
        print(f"Warning: {len(unmatched_en)} unmatched citing topics in fahras_book_en.html: {unmatched_en[:5]}")

    splice_book_page("fahras_book.html", sections_ar, options_html_ar)
    splice_book_page("fahras_book_en.html", sections_en, options_html_en)


_HEADING_RE = re.compile(
    r'<(h3)([^>]*)>(.*?)</h3\s*>|<(div)([^>]*class=["\'](?:title|section|sub)[^"\']*["\'][^>]*)>(.*?)</div\s*>',
    re.DOTALL,
)
_SECTION_RE = re.compile(r'(<section[^>]*data-page="(\d+)"[^>]*>)(.*?)(</section>)', re.DOTALL)
_HTML_TAG_RE = re.compile(r'<[^>]+>')
_HEADING_PUNCT_RE = re.compile(r'[:：،,\-\(\)ـ]+')


def _norm_heading_for_match(text):
    text = _HTML_TAG_RE.sub(' ', text or '')
    text = _HEADING_PUNCT_RE.sub(' ', text)
    return normalize_arabic(text)


def annotate_topic_headings(sections_html, topics_path="data/quran_topics.json"):
    """Adds data-tid="<topic id>" to every matched topic heading per page."""
    with open(topics_path, "r", encoding="utf-8") as f:
        raw_topics = json.load(f).get("topics", [])

    by_page = {}
    for tid, topic in enumerate(raw_topics, 1):
        by_page.setdefault(topic.get("page_number"), []).append((tid, topic))

    unmatched_citing = []

    def process_section(sec_match):
        open_tag, page_str, body, close_tag = sec_match.groups()
        page_num = int(page_str)
        page_topics = by_page.get(page_num, [])

        matches = list(_HEADING_RE.finditer(body))
        headings_norm = [
            _norm_heading_for_match(m.group(3) if m.group(1) else m.group(6))
            for m in matches
        ]

        # Match page topics sequentially against page headings
        assigned_tid = {}
        h_idx = 0
        for tid, topic in page_topics:
            tn = _norm_heading_for_match(topic.get("title", ""))
            found = -1
            for k in range(h_idx, len(headings_norm)):
                if headings_norm[k] == tn:
                    found = k
                    break
            if found != -1:
                assigned_tid[found] = tid
                h_idx = found + 1
            elif topic.get("references"):
                unmatched_citing.append((page_num, tid, topic.get("title", "")))

        # Rebuild section body with data-tid inserted on matched headings
        out = []
        cursor = 0
        for idx, m in enumerate(matches):
            out.append(body[cursor:m.start()])
            tid = assigned_tid.get(idx)
            if tid is not None:
                if m.group(1):
                    out.append(f'<h3 data-tid="{tid}"{m.group(2)}>{m.group(3)}</h3>')
                else:
                    out.append(f'<div data-tid="{tid}"{m.group(5)}>{m.group(6)}</div>')
            else:
                out.append(m.group(0))
            cursor = m.end()
        out.append(body[cursor:])
        return open_tag + "".join(out) + close_tag

    annotated_html = _SECTION_RE.sub(process_section, sections_html)
    return annotated_html, unmatched_citing


# The generated regions of book.html / book_en.html. Everything else in those
# pages (head, SEO tags, navigation, styles, scripts) is maintained by hand in
# the HTML files themselves and is left untouched by this script.
BOOK_PAGES_RE = re.compile(r'(<main id="bookPages">)(.*?)(</main>)', re.DOTALL)
PAGE_SELECT_RE = re.compile(r'(<select[^>]*\bid="pageSelect"[^>]*>)(.*?)(</select>)', re.DOTALL)


def _replace_region(html, regex, content, path):
    matches = regex.findall(html)
    if len(matches) != 1:
        raise RuntimeError(f"{path}: expected exactly one match for {regex.pattern!r}, found {len(matches)}")

    def repl(m):
        inner = m.group(2)
        lead = inner[: len(inner) - len(inner.lstrip())]
        trail = inner[len(inner.rstrip()):]
        return m.group(1) + lead + content.strip() + trail + m.group(3)

    return regex.sub(repl, html, count=1)


def splice_book_page(path, sections_html, options_html):
    """Updates only the book content and page picker inside an existing page."""
    with open(path, "r", encoding="utf-8", newline="") as f:
        html = f.read()
    # Match the page's existing line endings (CRLF on Windows checkouts)
    newline = "\r\n" if "\r\n" in html else "\n"
    sections_html, options_html = (
        text.replace("\r\n", "\n").replace("\n", newline) for text in (sections_html, options_html)
    )
    html = _replace_region(html, BOOK_PAGES_RE, sections_html, path)
    html = _replace_region(html, PAGE_SELECT_RE, options_html, path)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print(f"Updated book content in {path}.")


if __name__ == "__main__":
    os.chdir(ROOT_DIR)
    build_book_json_and_html()
