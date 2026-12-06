#!/usr/bin/env python3
"""Runs every committed-data and HTML generator in dependency order (R5).

Usage:
    python scripts/rebuild_all.py          # regenerate all outputs in place
    python scripts/rebuild_all.py --check  # regenerate and fail if any committed output drifts

Order of generators:
  1. scripts/export_book_data.py  -> data/quran_topics_book.json, fahras_book.html, fahras_book_en.html
  2. scripts/export_mujam_book.py -> data/mujam_curated.md, mujam_book.html, mujam_book_en.html
  3. scripts/build_db.py          -> data/quran_topics.db, data/quran_topics_with_ayahs.json,
                                     data/quran_ayah_statistics.json, data/mujam_ayah_statistics.json,
                                     data/combined_ayah_statistics.json
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from typing import Dict, List, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GENERATORS: List[Tuple[str, str]] = [
    ("Book 1 JSON & HTML pages", "scripts/export_book_data.py"),
    ("Book 2 Markdown & HTML pages", "scripts/export_mujam_book.py"),
    ("Multi-book SQLite DB & statistics JSONs", "scripts/build_db.py"),
    ("Phase 7a Combined Index candidates report", "scripts/combined_index/match_topics.py"),
]

TEXT_OUTPUTS: List[str] = [
    "data/quran_topics_book.json",
    "fahras_book.html",
    "fahras_book_en.html",
    "data/mujam_curated.md",
    "mujam_book.html",
    "mujam_book_en.html",
    "data/quran_topics_with_ayahs.json",
    "data/quran_ayah_statistics.json",
    "data/mujam_ayah_statistics.json",
    "data/combined_ayah_statistics.json",
    "reports/combined_index_candidates.json",
    "reports/combined_index_candidates.html",
]

DB_OUTPUT = "data/quran_topics.db"


def _text_digest(rel_path: str) -> str:
    full = os.path.join(REPO_ROOT, rel_path)
    with open(full, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _sqlite_logical_digest(db_path: str) -> str:
    """Computes a cross-platform logical digest of SQLite schema, tables, views, and FTS counts.

    Comparing logical contents avoids false failures when SQLite versions across
    Windows and Linux produce slightly different B-tree page layouts for identical rows.
    """
    h = hashlib.sha256()
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        schema_rows = cur.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' "
            "  AND name NOT LIKE '%_fts_%' "
            "  AND name NOT LIKE 'fts_%_%' "
            "ORDER BY type, name"
        ).fetchall()

        tables: List[str] = []
        views: List[str] = []
        fts_tables: List[str] = []

        for obj_type, name, sql in schema_rows:
            h.update(repr((obj_type, name, sql)).encode("utf-8"))
            h.update(b"\n")
            sql_upper = (sql or "").upper()
            if obj_type == "table":
                if "USING FTS5" in sql_upper:
                    fts_tables.append(name)
                elif not any(name.startswith(f"{ft}_") for ft in fts_tables):
                    tables.append(name)
            elif obj_type == "view":
                views.append(name)

        # Filter out shadow tables belonging to any FTS5 virtual table
        shadow_prefixes = tuple(f"{ft}_" for ft in fts_tables)
        tables = [t for t in tables if not t.startswith(shadow_prefixes)]

        for table in tables:
            h.update(f"TABLE:{table}\n".encode("utf-8"))
            for row in cur.execute(f'SELECT * FROM "{table}"'):
                h.update(repr(row).encode("utf-8"))
                h.update(b"\n")

        for view in views:
            h.update(f"VIEW:{view}\n".encode("utf-8"))
            for row in cur.execute(f'SELECT * FROM "{view}"'):
                h.update(repr(row).encode("utf-8"))
                h.update(b"\n")

        for fts in fts_tables:
            cnt = cur.execute(f'SELECT COUNT(*) FROM "{fts}"').fetchone()[0]
            h.update(f"FTS:{fts}:{cnt}\n".encode("utf-8"))
    finally:
        conn.close()
    return h.hexdigest()


def run_generators() -> None:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    for label, script_rel in GENERATORS:
        script_abs = os.path.join(REPO_ROOT, script_rel)
        print(f"==> [{label}] {script_rel}")
        proc = subprocess.run(
            [sys.executable, script_abs],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            if proc.stdout:
                print(proc.stdout, file=sys.stderr)
            if proc.stderr:
                print(proc.stderr, file=sys.stderr)
            raise RuntimeError(f"Generator failed ({proc.returncode}): {script_rel}")


def check_rebuild() -> int:
    before_text: Dict[str, str] = {rel: _text_digest(rel) for rel in TEXT_OUTPUTS}
    db_abs = os.path.join(REPO_ROOT, DB_OUTPUT)
    before_db_digest = _sqlite_logical_digest(db_abs)

    # Back up the committed DB bytes so --check leaves the working tree untouched when valid
    with tempfile.TemporaryDirectory(prefix="rebuild_check_") as tmpdir:
        db_backup = os.path.join(tmpdir, "quran_topics.db")
        shutil.copy2(db_abs, db_backup)
        try:
            run_generators()
            drifted: List[str] = []
            for rel, old_hash in before_text.items():
                new_hash = _text_digest(rel)
                if new_hash != old_hash:
                    drifted.append(rel)

            after_db_digest = _sqlite_logical_digest(db_abs)
            if after_db_digest != before_db_digest:
                drifted.append(f"{DB_OUTPUT} (logical schema/rows/views changed)")
        finally:
            shutil.copy2(db_backup, db_abs)

    if drifted:
        print("\nERROR: Generated files are out of sync with their generators:", file=sys.stderr)
        for item in drifted:
            print(f"  - {item}", file=sys.stderr)
        print("\nRun `PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py` and commit the updates.", file=sys.stderr)
        return 1

    print(f"\nOK: All {len(TEXT_OUTPUTS)} text/JSON/HTML outputs and {DB_OUTPUT} match their generators exactly.")
    return 0


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild all generated QuranSubjectsIndex datasets and HTML pages.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that every committed generated file matches its generator; exit non-zero on drift.",
    )
    args = parser.parse_args(argv)
    try:
        if args.check:
            return check_rebuild()
        run_generators()
        print("\nRebuild complete.")
        return 0
    except RuntimeError as err:
        print(f"Rebuild failed: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
