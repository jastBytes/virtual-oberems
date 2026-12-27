#!/usr/bin/env python3
"""Finds unknown names and wrong numbers of arguments in game/*.js, without running the game. Usage: python3 tests/names.py

Needs Node.js; npx fetches the TypeScript compiler, which only reads the files. Only the errors in CODES count, the rest of its output is noise in untyped code.
A global that is set outside of the checked files (game/index.html) is declared in tests/globals.d.ts.
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODES = {"2304", "2552", "2554", "2555", "2588"}  # unknown name (two kinds), number of arguments (two kinds), assignment to a const
TSC = ["npx", "--yes", "--package=typescript@5.9.3", "tsc", "--noEmit", "--allowJs", "--checkJs", "--strict", "false", "--pretty", "false", "--target", "esnext", "--lib", "esnext,dom,dom.iterable"]

order = re.search(r"for \(const f of \[('season\.js'.*?)\]\)", (ROOT / "game" / "index.html").read_text(encoding="utf-8"))
files = ["game/" + f for f in re.findall(r"'([^']+)'", order[1])] if order else sys.exit("list of scripts not found in game/index.html")
run = subprocess.run([*TSC, "tests/globals.d.ts", *files], cwd=ROOT, capture_output=True, text=True)
errors = re.findall(r"^(\S+?)\((\d+),(\d+)\): error TS(\d+): (.*)$", run.stdout, re.M)
# every run has some of the noise; none at all, or a syntax error (TS1...), means that the check itself did not work
if not errors or re.search(r"^error TS", run.stdout, re.M) or any(len(e[3]) == 4 and e[3][0] == "1" for e in errors):
    sys.exit("The check did not work:\n" + (run.stdout + run.stderr)[:3000])
bad = [e for e in errors if e[3] in CODES]
for f, line, col, code, text in bad:
    print(f"{f}:{line}:{col} {text} (TS{code})")
print(f"{len(files)} files, {len(bad)} errors")
sys.exit(bool(bad))
