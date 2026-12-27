#!/usr/bin/env python3
"""Writes a checksum of every file into index.html, so that the browser never mixes cached files of two versions, and the commit, so that players can say which version they have. The checksums also tell a running game that there is a new version (newer() in game.js), so index.html is among them. Usage: python3 tools/stamp.py game [commit]

Changes index.html in place. Only tools/build_site.sh runs it, on the copies that pages.yml publishes; the repo keeps the empty values.
"""
import hashlib, json, pathlib, re, sys

MARK = "const VER = {};"
BUILD = "const BUILD = '';"


def stamp(folder, commit=""):
    folder = pathlib.Path(folder); html = (folder / "index.html").read_text(encoding="utf-8")
    for mark in (MARK, BUILD):
        if html.count(mark) != 1:
            sys.exit(f"index.html must contain '{mark}' once")
    if not re.fullmatch("[0-9a-f]*", commit):
        sys.exit(f"not a commit: {commit}")
    ver = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:8] for f in sorted(folder.iterdir()) if f.suffix in (".html", ".js", ".json", ".bin", ".webp", ".jpg")}
    return html.replace(MARK, f"const VER = {json.dumps(ver, separators=(',', ':'))};").replace(BUILD, f"const BUILD = '{commit[:7]}';")


if __name__ == "__main__":
    html = stamp(*sys.argv[1:3]); (pathlib.Path(sys.argv[1]) / "index.html").write_text(html, encoding="utf-8")
