#!/usr/bin/env python3
"""Builds the deployable GitHub Pages site into _site/.

Only public files are copied: the site pages, assets/, data/, the Book 2
pages and reports, and the files they link to. Extraction workspaces,
scripts, tests and the 140 MB Book 2 scan stay in the repository and are
never published (the scan is linked from GitHub instead).

While copying, the build:
  * stamps one version on every assets/*.js and assets/*.css URL, so a
    deploy never mixes new HTML with cached old scripts;
  * points links to files kept out of the site at their GitHub copies;
  * fails if a copied file is a Git LFS pointer, or if any page links to
    a local file that is not in the site.

Usage:
    python scripts/build_site.py              # build into _site/
    python scripts/build_site.py --out DIR    # build elsewhere
    python scripts/build_site.py --version X  # version to stamp (default: git commit)
"""

import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GITHUB_REPO_URL = "https://github.com/mohamed-soubhi/QuranSubjectsIndex"

# Every site page at the repository root is public.
ROOT_PATTERNS = ["*.html"]

# Other public files and folders (paths relative to the repository root).
PUBLIC_FILES = [
    ".nojekyll",
    "favicon.svg",
    "site.webmanifest",
    "sitemap.xml",
    "robots.txt",
    # Small source PDFs stay on GitHub Pages so browsers open them inline as application/pdf (G2)
    "BOOK_27464_1.pdf",                                           # 14.3 MB Book 1 PDF
    "mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf", # 5.9 MB Book 2 PDF
    # Book 2 workspace audit companions linked from reports/mujam_audit.html
    "mujam_mawadi_alquran/ERRATA_REPORT.md",
    "mujam_mawadi_alquran/COMPARISON_AUDIT_REPORT.md",
    "mujam_mawadi_alquran/PHASE_A_REVIEW_LOOP.html",
    "mujam_mawadi_alquran/BASELINE.md",
    "mujam_mawadi_alquran/phase_a_decisions.json",
]
PUBLIC_DIRS = {
    "assets": [],
    # Keep only the 6 runtime JSON files fetched by the web app; heavy download-only
    # datasets (DB, full-text JSON, book JSON, Markdown exports) are linked externally.
    "data": [
        "cache/*",
        "columns/*",
        "quran_topics.db",
        "quran_topics_with_ayahs.json",
        "quran_topics_book.json",
        "quran_topics_index.md",
        "mujam_curated.md",
        "validation_report.json",
    ],
    "reports": [],
    "screenshots": ["*.gif", "0*_*.png"],  # README-only previews stay in repo, not Pages _site/
}

# Files kept out of _site/ whose links are rewritten automatically during build:
# - Git LFS files map to GitHub Release downloads (/releases/latest/download/...) so visitor
#   downloads never consume monthly Git LFS bandwidth (G1).
# - Non-LFS regular repo files map to GitHub raw (/raw/main/...).
# Every key is verified to exist on disk during build (G5).
RELEASE_FILES = {
    "data/quran_topics.db": "quran_topics.db",                              # 13.7 MB SQLite DB (LFS)
    "data/quran_topics_with_ayahs.json": "quran_topics_with_ayahs.json",    # 17.5 MB full-text JSON (LFS)
    "mujam_mawadi_alquran/muallim-tajwid.pdf": "muallim-tajwid.pdf",        # 140 MB full Mushaf scan (LFS)
}
REPO_RAW_FILES = {
    "data/quran_topics_book.json",                                          # 3.4 MB book-layout JSON
    "data/quran_topics_index.md",                                           # Book 1 Markdown dump
    "data/mujam_curated.md",                                                # Book 2 Markdown dump
}
EXTERNAL_FILES = set(RELEASE_FILES) | REPO_RAW_FILES

LFS_POINTER_PREFIX = b"version https://git-lfs"

ASSET_URL_RE = re.compile(
    r"""((?:src|href)\s*=\s*["'](?:\.\./)*assets/[^"'?#]+\.(?:js|css))(?:\?v=[^"'#]*)?(["'#])"""
)
# Local references: href/src attributes, plus quoted file paths in inline scripts
# (data URLs passed to fetch through page configs).
LOCAL_REF_RE = re.compile(
    r"""(?:href|src)\s*=\s*["']([^"'#?]+)"""
    r"""|["'`]((?:\.\./)*[A-Za-z0-9_./%\-]+\.(?:json|html|pdf|db|md|js|css|svg|png|jpg|csv|webmanifest|xml|txt))(?:\?[^"'`]*)?["'`]"""
)


def github_file_url(rel_path: str) -> str:
    if rel_path in RELEASE_FILES:
        return f"{GITHUB_REPO_URL}/releases/latest/download/{quote(RELEASE_FILES[rel_path])}"
    return f"{GITHUB_REPO_URL}/raw/main/{quote(rel_path)}"


def verify_external_files_exist() -> None:
    """Fails fast if any path listed in EXTERNAL_FILES was renamed or removed (G5)."""
    missing = [rel for rel in sorted(EXTERNAL_FILES) if not os.path.isfile(os.path.join(ROOT, rel))]
    if missing:
        raise FileNotFoundError(
            "External file(s) listed in scripts/build_site.py are missing from the repository: "
            + ", ".join(missing)
        )


def current_version() -> str:
    sha = os.environ.get("GITHUB_SHA", "")
    if sha:
        return sha[:8]
    try:
        out = subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True)
        return out.stdout.strip() or "dev"
    except (OSError, subprocess.CalledProcessError):
        return "dev"


def collect_files() -> List[str]:
    """Returns the sorted list of public files, relative to the repository root."""
    files = set()
    for pattern in ROOT_PATTERNS:
        for name in os.listdir(ROOT):
            if fnmatch.fnmatch(name, pattern) and os.path.isfile(os.path.join(ROOT, name)):
                files.add(name)
    for rel in PUBLIC_FILES:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            raise FileNotFoundError(f"Public file listed in build_site.py is missing: {rel}")
        files.add(rel)
    for folder, excludes in PUBLIC_DIRS.items():
        base = os.path.join(ROOT, folder)
        for dirpath, _dirnames, filenames in os.walk(base):
            for name in filenames:
                rel_in_folder = os.path.relpath(os.path.join(dirpath, name), base).replace(os.sep, "/")
                if any(fnmatch.fnmatch(rel_in_folder, pat) for pat in excludes):
                    continue
                files.add(f"{folder}/{rel_in_folder}")
    return sorted(files)


def is_lfs_pointer(path: str) -> bool:
    with open(path, "rb") as f:
        return f.read(len(LFS_POINTER_PREFIX)) == LFS_POINTER_PREFIX


def rewrite_html(html: str, rel_path: str, version: str) -> str:
    """Stamps the asset version and points links to external files at GitHub."""
    html = ASSET_URL_RE.sub(lambda m: f"{m.group(1)}?v={version}{m.group(2)}", html)
    page_dir = os.path.dirname(rel_path)
    for ext_rel in EXTERNAL_FILES:
        target_from_page = os.path.relpath(ext_rel, page_dir or ".").replace(os.sep, "/")
        for form in {target_from_page, quote(target_from_page)}:
            for quote_char in ('"', "'"):
                html = html.replace(f"{quote_char}{form}{quote_char}",
                                    f"{quote_char}{github_file_url(ext_rel)}{quote_char}")
    return html


def find_broken_refs(out_dir: str) -> List[Tuple[str, str]]:
    """Returns (page, reference) pairs for local links whose target is not in out_dir."""
    broken = []
    for dirpath, _dirnames, filenames in os.walk(out_dir):
        for name in filenames:
            if not name.endswith(".html"):
                continue
            page_path = os.path.join(dirpath, name)
            page_rel = os.path.relpath(page_path, out_dir).replace(os.sep, "/")
            with open(page_path, encoding="utf-8") as f:
                html = f.read()
            for m in LOCAL_REF_RE.finditer(html):
                ref = m.group(1) or m.group(2)
                if (not ref or "${" in ref or ref.startswith("/")
                        or re.match(r"^[a-z][a-z0-9+.\-]*:", ref, re.I)):
                    continue   # template, site-absolute fallback, or http:/mailto:/data:/javascript:
                target = os.path.normpath(os.path.join(os.path.dirname(page_path), unquote(ref)))
                if not os.path.exists(target):
                    broken.append((page_rel, ref))
    return broken


def build(out_dir: str, version: Optional[str] = None) -> Dict[str, object]:
    """Builds the site into out_dir and returns a summary. Raises RuntimeError on problems."""
    version = version or current_version()
    out_dir = os.path.abspath(out_dir)
    if out_dir == ROOT or not os.path.basename(out_dir):
        raise RuntimeError(f"Refusing to build into {out_dir}")
    # Empty the folder rather than deleting it: on Windows a folder that is open
    # in a terminal or editor cannot be removed, but its contents can.
    os.makedirs(out_dir, exist_ok=True)
    for entry in os.scandir(out_dir):
        if entry.is_dir(follow_symlinks=False):
            shutil.rmtree(entry.path)
        else:
            os.remove(entry.path)

    verify_external_files_exist()
    files = collect_files()
    pointers = []
    total_bytes = 0
    for rel in files:
        src = os.path.join(ROOT, rel)
        dst = os.path.join(out_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if is_lfs_pointer(src):
            pointers.append(rel)
        if rel.endswith(".html"):
            with open(src, encoding="utf-8") as f:
                html = f.read()
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(rewrite_html(html, rel, version))
        else:
            shutil.copy2(src, dst)
        total_bytes += os.path.getsize(dst)

    problems = []
    if pointers:
        problems.append("Git LFS pointer files (run `git lfs pull`): " + ", ".join(pointers))
    broken = find_broken_refs(out_dir)
    if broken:
        problems.append("Links to files missing from the site:\n  " +
                        "\n  ".join(f"{page} -> {ref}" for page, ref in broken))
    if problems:
        raise RuntimeError("\n".join(problems))

    return {"out_dir": out_dir, "files": len(files), "bytes": total_bytes, "version": version}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=os.path.join(ROOT, "_site"), help="output folder (default: _site)")
    parser.add_argument("--version", help="version stamped on asset URLs (default: git commit)")
    args = parser.parse_args(argv)
    try:
        summary = build(args.out, args.version)
    except (RuntimeError, FileNotFoundError) as err:
        print(f"Site build failed:\n{err}", file=sys.stderr)
        return 1
    print(f"Built {summary['files']} files ({summary['bytes'] / 1024 / 1024:.1f} MB) "
          f"into {summary['out_dir']} with asset version {summary['version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
