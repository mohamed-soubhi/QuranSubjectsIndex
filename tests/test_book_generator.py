"""Guards against book.html / book_en.html drifting from export_book_data.py.

The generator only writes the book content inside <main id="bookPages"> and the
page-picker options. Re-running it must reproduce the committed pages exactly;
if this fails, the book content was edited by hand (fix the generator or its
inputs instead) or the generator changed without regenerating the pages.
"""

import json
import os
import shutil

import pytest

import export_book_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUTS = [
    "claude-extraction/quran_index.json",
    "claude-extraction/quran_index.html",
    "data/quran_text_hafs.json",
]
PAGES = ["book.html", "book_en.html"]


@pytest.fixture(scope="module")
def generated_dir(tmp_path_factory):
    work = tmp_path_factory.mktemp("book_generator")
    for rel in INPUTS + PAGES:
        os.makedirs(work / os.path.dirname(rel), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, rel), work / rel)

    cwd = os.getcwd()
    os.chdir(work)
    try:
        export_book_data.build_book_json_and_html()
    finally:
        os.chdir(cwd)
    return work


@pytest.mark.parametrize("page", PAGES)
def test_generator_reproduces_committed_page(generated_dir, page):
    with open(os.path.join(ROOT, page), "rb") as f:
        committed = f.read().replace(b"\r\n", b"\n")
    with open(generated_dir / page, "rb") as f:
        generated = f.read().replace(b"\r\n", b"\n")
    assert generated == committed, f"{page} differs from export_book_data.py output"


def test_generator_reproduces_book_json(generated_dir):
    with open(os.path.join(ROOT, "data", "quran_topics_book.json"), encoding="utf-8") as f:
        committed = json.load(f)
    with open(generated_dir / "data" / "quran_topics_book.json", encoding="utf-8") as f:
        assert json.load(f) == committed


def test_every_book_page_has_an_anchor():
    with open(os.path.join(ROOT, "book.html"), encoding="utf-8") as f:
        html = f.read()
    assert html.count("<section data-page=") == 0
    assert html.count('<section id="page-') == 48
