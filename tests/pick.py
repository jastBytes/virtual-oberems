#!/usr/bin/env python3
"""Which browser tests does a change need? Usage: git diff --name-only --no-renames A B | python3 tests/pick.py case ...   prints those of the cases that have to run

The files of the game share one global scope, so any change to them needs all cases. Only what surely has no influence is left out, and an unknown file needs all, too.
"""
import re, sys

NONE = re.compile(r"[^/]+\.md|LICENSE|LICENSES/.*|REUSE\.toml|\.editorconfig|\.gitignore|docs/.*|\.github/(?!workflows/test\.yml|ISSUE_TEMPLATE/1_fehler\.yml).*|tools/(?!stamp\.py).*|tests/(lang|names)\.py|tests/globals\.d\.ts")  # photo.py reads 1_fehler.yml, loading.py uses stamp.py; make check covers the last ones


def pick(files, cases):
    own = set()
    for f in files:
        case = re.fullmatch(r"tests/cases/(\w+)\.py", f)
        if case:
            own.add(case[1])
        elif not NONE.fullmatch(f):
            return cases
    return [c for c in cases if c in own]


if __name__ == "__main__":
    files = sys.stdin.read().splitlines()
    print(*pick(files, sys.argv[1:]) if files else sys.argv[1:])  # no list of files: rather too many tests than none
