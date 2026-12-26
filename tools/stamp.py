#!/usr/bin/env python3
"""Writes a checksum of every file into index.html, so that the browser never mixes cached files of two versions. Usage: python3 tools/stamp.py game

Changes index.html in place. Only pages.yml runs it, on the copy it publishes; the repo keeps the empty list.
"""
import hashlib, json, pathlib, sys

MARK = "const VER = {};"


def stamp(folder):
    folder = pathlib.Path(folder); html = (folder / "index.html").read_text(encoding="utf-8")
    if html.count(MARK) != 1:
        sys.exit(f"index.html must contain '{MARK}' once")
    ver = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:8] for f in sorted(folder.iterdir()) if f.suffix in (".js", ".json", ".bin", ".webp", ".jpg")}
    return html.replace(MARK, f"const VER = {json.dumps(ver, separators=(',', ':'))};")


if __name__ == "__main__":
    html = stamp(sys.argv[1]); (pathlib.Path(sys.argv[1]) / "index.html").write_text(html, encoding="utf-8")
