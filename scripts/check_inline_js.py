"""Syntax-checks the site's JavaScript: inline <script> blocks and assets/*.js.

A single stray brace silently breaks a whole page (the explorer once rendered
nothing because of this). This runs each classic inline script and each .js
file through `node --check` and parses each JSON-LD block.

Usage: python scripts/check_inline_js.py [file.html|file.js ...]
       (default: all root *.html and assets/*.js)
Exit code is non-zero if any block fails. Requires Node.js on PATH.
"""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SCRIPT_RE = re.compile(r"<script([^>]*)>(.*?)</script>", re.S | re.I)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def line_of(html: str, offset: int) -> int:
    return html.count("\n", 0, offset) + 1


def check_js_file(path: str, node: str) -> list:
    """Returns a list of human-readable error strings for one .js file."""
    result = subprocess.run([node, "--check", path], capture_output=True, text=True, encoding="utf-8")
    if result.returncode == 0:
        return []
    m = re.search(r"\.js:(\d+)", result.stderr)
    detail = next((l for l in result.stderr.splitlines() if "Error" in l), result.stderr.strip())
    return [f"{path}:{m.group(1) if m else 1}: {detail}"]


def check_file(path: str, node: str) -> list:
    """Returns a list of human-readable error strings for one HTML file."""
    if path.endswith(".js"):
        return check_js_file(path, node)
    with open(path, encoding="utf-8") as f:
        html = f.read()

    errors = []
    for match in SCRIPT_RE.finditer(html):
        attrs, body = match.group(1), match.group(2)
        start_line = line_of(html, match.start(2))
        if "src=" in attrs or not body.strip():
            continue

        if "ld+json" in attrs:
            try:
                json.loads(body)
            except json.JSONDecodeError as exc:
                errors.append(f"{path}:{start_line + exc.lineno - 1}: invalid JSON-LD: {exc.msg}")
            continue
        if "type=" in attrs and "javascript" not in attrs and "module" not in attrs:
            continue  # templates, data blocks, etc.

        suffix = ".mjs" if "module" in attrs else ".js"
        fd, tmp = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(body)
            result = subprocess.run([node, "--check", tmp], capture_output=True, text=True, encoding="utf-8")
        finally:
            os.remove(tmp)

        if result.returncode != 0:
            # node reports "<tmpfile>:<line>"; translate it back to the HTML line
            m = re.search(re.escape(os.path.basename(tmp)) + r":(\d+)", result.stderr)
            line = start_line + int(m.group(1)) - 1 if m else start_line
            detail = next((l for l in result.stderr.splitlines() if "Error" in l), result.stderr.strip())
            errors.append(f"{path}:{line}: {detail}")
    return errors


def main(argv: list) -> int:
    node = shutil.which("node")
    if not node:
        print("check_inline_js: Node.js is required (node not found on PATH)", file=sys.stderr)
        return 2

    files = argv or (sorted(glob.glob(os.path.join(ROOT, "*.html")))
                     + sorted(glob.glob(os.path.join(ROOT, "assets", "*.js"))))
    errors = [e for path in files for e in check_file(path, node)]
    for e in errors:
        print(e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
