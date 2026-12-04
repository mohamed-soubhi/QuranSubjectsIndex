"""Tests for data/quran_ayah_statistics.json, v_ayah_topic_stats, Topic ID Contract,
label uniqueness, and Python/JS label parity."""

import json
import os
import shutil
import subprocess

import pytest

from src.db import get_ayah_tag_summary, get_connection, get_top_tagged_ayahs, get_untagged_ayahs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS_JSON_PATH = os.path.join(ROOT, "data", "quran_ayah_statistics.json")
TOPICS_JSON_PATH = os.path.join(ROOT, "data", "quran_topics.json")


@pytest.fixture(scope="module")
def stats_data():
    assert os.path.exists(STATS_JSON_PATH), "data/quran_ayah_statistics.json must exist."
    with open(STATS_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_stats_json_schema_and_summary(stats_data):
    assert stats_data["schema"] == "quranic-ayah-statistics-v1"
    assert stats_data["riwayah"] == "hafs_an_asim"
    assert stats_data["metadata"]["kufi_total_ayahs"] == 6236
    assert stats_data["metadata"]["total_surahs"] == 114
    assert stats_data["metadata"]["version"] == "2.0.0"

    s = stats_data["summary"]
    assert s["total_ayahs"] == 6236
    assert s["tagged_ayahs"] == 5534
    assert s["untagged_ayahs"] == 702
    assert s["tagged_ayahs"] + s["untagged_ayahs"] == s["total_ayahs"]
    assert s["total_tag_mappings"] == 18521
    assert s["single_citation_mappings"] + s["range_citation_mappings"] == s["total_tag_mappings"]
    assert s["total_unique_topics_citing_ayahs"] == 1126
    assert s["max_tags_on_single_ayah"] == 23
    assert s["max_major_topics_on_single_ayah"] == 11

    assert stats_data["top_ayahs"][0]["key"] == "2:177"
    assert stats_data["top_ayahs"][0]["tag_count"] == 23
    assert stats_data["top_ayahs"][0]["major_topic_count"] == 9

    assert stats_data["top_cross_major_ayahs"][0]["key"] == "5:48"
    assert stats_data["top_cross_major_ayahs"][0]["major_topic_count"] == 11
    assert stats_data["top_cross_major_ayahs"][0]["tag_count"] == 19

    untagged = stats_data["untagged_ayahs"]
    assert len(untagged) == 702
    assert len(set(untagged)) == 702
    assert set(untagged).isdisjoint(stats_data["ayahs"].keys())
    assert untagged[0] == "2:1"

    db_untagged = [f"{r['surah_number']}:{r['ayah_number']}" for r in get_untagged_ayahs()]
    assert db_untagged == untagged
    baqarah_untagged = [r["ayah_number"] for r in get_untagged_ayahs(surah_number=2)]
    assert baqarah_untagged == [1, 35, 88, 124, 138, 182]


def test_distribution_continuous_and_sums_to_kufi_total(stats_data):
    dist = stats_data["distribution"]
    max_tags = stats_data["summary"]["max_tags_on_single_ayah"]
    assert [d["tag_count"] for d in dist] == list(range(0, max_tags + 1))
    assert sum(d["ayah_count"] for d in dist) == 6236
    assert dist[0]["ayah_count"] == stats_data["summary"]["untagged_ayahs"]


def test_surah_stats_cover_all_114_surahs(stats_data):
    surahs = stats_data["surah_stats"]
    assert len(surahs) == 114
    assert [s["surah_number"] for s in surahs] == list(range(1, 115))
    assert sum(s["total_ayahs"] for s in surahs) == 6236
    assert sum(s["tagged_ayahs"] for s in surahs) == stats_data["summary"]["tagged_ayahs"]
    assert sum(s["total_tags"] for s in surahs) == stats_data["summary"]["total_tag_mappings"]


def test_per_ayah_invariant_and_no_duplicate_db_triples(stats_data):
    for key, rec in stats_data["ayahs"].items():
        assert rec["s"] + rec["r"] == len(rec["t"]), f"s + r != len(t) for {key}"
        assert len(rec["t"]) == len(set(rec["t"])), f"Duplicate topic IDs for {key}"

    conn = get_connection()
    try:
        dups = conn.execute("""
            SELECT COUNT(*) FROM (
                SELECT topic_id, surah_number, ayah_number
                FROM topic_ayahs
                GROUP BY topic_id, surah_number, ayah_number
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]
        assert dups == 0, f"Expected 0 duplicate (topic_id, surah, ayah) triples, found {dups}"
    finally:
        conn.close()


def test_stats_json_matches_sqlite_view_and_db_helpers(stats_data):
    # Summary helper must match JSON summary identically
    assert get_ayah_tag_summary() == stats_data["summary"]

    # Top tagged Ayahs helper
    top10 = get_top_tagged_ayahs(limit=10)
    assert len(top10) == 10
    assert top10[0]["surah_number"] == 2 and top10[0]["ayah_number"] == 177
    assert top10[0]["tag_count"] == 23

    top_baqarah = get_top_tagged_ayahs(limit=5, surah_number=2)
    assert all(r["surah_number"] == 2 for r in top_baqarah)
    assert top_baqarah[0]["ayah_number"] == 177

    # Per-Ayah exact parity with v_ayah_topic_stats
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT surah_number, ayah_number, tag_count, major_topic_count,
                   single_tag_count, range_tag_count
            FROM v_ayah_topic_stats
        """).fetchall()
    finally:
        conn.close()

    assert len(rows) == 6236
    ayahs = stats_data["ayahs"]
    for r in rows:
        key = f"{r['surah_number']}:{r['ayah_number']}"
        if r["tag_count"] == 0:
            assert key not in ayahs
        else:
            rec = ayahs[key]
            assert len(rec["t"]) == r["tag_count"], f"tag_count mismatch for {key}"
            assert rec["m"] == r["major_topic_count"], f"major_topic_count mismatch for {key}"
            assert rec["s"] == r["single_tag_count"], f"single_tag_count mismatch for {key}"
            assert rec["r"] == r["range_tag_count"], f"range_tag_count mismatch for {key}"


def test_topic_id_contract_across_json_db_and_stats(stats_data):
    with open(TOPICS_JSON_PATH, "r", encoding="utf-8") as f:
        raw_topics = json.load(f)["topics"]

    conn = get_connection()
    try:
        db_topics = {
            row["id"]: row["title"]
            for row in conn.execute("SELECT id, title FROM topics WHERE book_id = 'book_1'")
        }
    finally:
        conn.close()

    assert len(db_topics) == len(raw_topics)
    for tid, raw in enumerate(raw_topics, 1):
        assert db_topics[tid] == raw["title"].strip(), f"DB title mismatch for topic {tid}"

    for tid_str, topic in stats_data["topics"].items():
        tid = int(tid_str)
        assert topic["id"] == tid
        assert topic["title"] == db_topics[tid]
        assert topic["title"] == raw_topics[tid - 1]["title"].strip()


def test_all_topic_labels_unique_and_well_formed(stats_data):
    labels = []
    for topic in stats_data["topics"].values():
        lbl = topic["label"]
        assert lbl, f"Empty label for topic {topic['id']}"
        assert not lbl.startswith("›"), f"Empty context prefix in label: {lbl!r}"
        parts = [p.strip() for p in lbl.split("›")]
        assert all(parts), f"Blank segment in label: {lbl!r}"
        if len(parts) == 2:
            assert parts[0] != parts[1], f"Doubled segment in label: {lbl!r}"
        labels.append(lbl)

    assert len(labels) == len(set(labels)), "Duplicate labels found in stats_data['topics']"


def test_js_topic_labels_parity_with_python_exporter(stats_data):
    """Runs assets/topic-labels.js through Node and asserts exact parity with export_ayah_statistics.py."""
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js not installed")

    script = r"""
const fs = require('fs');
const path = require('path');
const TopicLabels = require(path.resolve('assets/topic-labels.js'));
const metaSrc = fs.readFileSync(path.resolve('assets/quran-meta.js'), 'utf8');
const maxAyahs = new Function(metaSrc + '; return SURAH_MAX_AYAHS;')();
const rawTopics = JSON.parse(fs.readFileSync(path.resolve('data/quran_topics.json'), 'utf8')).topics;
const idx = TopicLabels.buildAyahTagIndex(rawTopics, maxAyahs);
process.stdout.write(JSON.stringify(idx));
"""
    res = subprocess.run([node, "-e", script], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, res.stderr

    js_idx = json.loads(res.stdout)
    assert set(js_idx["topics"].keys()) == set(stats_data["topics"].keys())
    for tid_str, py_topic in stats_data["topics"].items():
        js_topic = js_idx["topics"][tid_str]
        assert js_topic["label"] == py_topic["label"], f"Label mismatch for topic {tid_str}"
        assert js_topic["display_title"] == py_topic["display_title"], f"display_title mismatch for topic {tid_str}"

    assert set(js_idx["ayahs"].keys()) == set(stats_data["ayahs"].keys())
    for key, py_rec in stats_data["ayahs"].items():
        assert js_idx["ayahs"][key] == py_rec["t"], f"Topic ID list mismatch for Ayah {key}"


def test_untagged_ayahs_absent_from_all_ranges_and_book_sources(stats_data):
    """Cross-checks untagged_ayahs against all ranges in quran_topics.json, SQLite
    reference_ayahs, book.html .a-ref spans, and quran_topics_book.json."""
    import re

    untagged = set(stats_data["untagged_ayahs"])

    # 1. data/quran_topics.json (including guard against inverted ranges)
    with open(TOPICS_JSON_PATH, "r", encoding="utf-8") as f:
        raw_topics = json.load(f)["topics"]
    covered_json = set()
    for t in raw_topics:
        for ref in t.get("references", []):
            s = int(ref["surah_number"])
            for a in ref.get("ayahs", []):
                if isinstance(a, list):
                    lo, hi = sorted((int(a[0]), int(a[1])))
                    assert int(a[0]) <= int(a[1]), f"Inverted range in quran_topics.json: {s}:{a}"
                    covered_json.update(f"{s}:{n}" for n in range(lo, hi + 1))
                else:
                    covered_json.add(f"{s}:{int(a)}")
    assert untagged.isdisjoint(covered_json)

    # 2. SQLite reference_ayahs
    conn = get_connection()
    try:
        inverted = conn.execute(
            "SELECT COUNT(*) FROM reference_ayahs WHERE from_ayah > to_ayah"
        ).fetchone()[0]
        assert inverted == 0
        for key in untagged:
            s, a = map(int, key.split(":"))
            hit = conn.execute(
                "SELECT 1 FROM reference_ayahs WHERE book_id = 'book_1' AND surah_number = ? AND from_ayah <= ? AND to_ayah >= ? LIMIT 1",
                (s, a, a),
            ).fetchone()
            assert hit is None, f"Untagged Ayah {key} matched SQLite reference_ayahs"
    finally:
        conn.close()

    # 3. fahras_book.html .a-ref spans
    with open(os.path.join(ROOT, "fahras_book.html"), "r", encoding="utf-8") as f:
        book_html = f.read()
    covered_book = set()
    for s_str, f_str, t_str in re.findall(
        r'class="a-ref" data-s="(\d+)" data-from="(\d+)" data-to="(\d+)"', book_html
    ):
        s, f_a, t_a = int(s_str), int(f_str), int(t_str)
        assert f_a <= t_a, f"Inverted .a-ref range in fahras_book.html: {s}:{f_a}-{t_a}"
        covered_book.update(f"{s}:{n}" for n in range(f_a, t_a + 1))
    assert untagged.isdisjoint(covered_book)

    # 4. data/quran_topics_book.json
    with open(os.path.join(ROOT, "data", "quran_topics_book.json"), "r", encoding="utf-8") as f:
        book_json = json.load(f)
    covered_book_json = set()
    for p in book_json["pages"]:
        for b in p["blocks"]:
            for cit in b.get("citations", []):
                s = cit["surah_number"]
                for ar in cit.get("ayah_ranges", []):
                    f_a, t_a = ar["from_ayah"], ar["to_ayah"]
                    if f_a is not None and t_a is not None:
                        assert f_a <= t_a, f"Inverted range in quran_topics_book.json: {s}:{f_a}-{t_a}"
                        covered_book_json.update(f"{s}:{n}" for n in range(f_a, t_a + 1))
    assert untagged.isdisjoint(covered_book_json)
