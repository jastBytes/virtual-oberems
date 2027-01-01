#!/usr/bin/env python3
"""Compares the German texts of the game with game/en.js, without running the game. Usage: python3 tests/lang.py

Finds texts in tr('...') and in index.html without a translation, translations nobody uses, lost placeholders, and a page of sources (#credits) whose paragraphs or links differ. Needs Node.js to read en.js.
Texts that reach tr() through a variable (names of missions, stamps, vehicles) are checked by tests/cases/lang.py.
"""
import collections, html.parser, json, pathlib, re, subprocess, sys

GAME = pathlib.Path(__file__).resolve().parent.parent / "game"
# the same in both languages, or shown in both
SAME = {"Virtual Oberems", "Pause", "Version", "Zoom", "Mission", *"WASDECHFTNM", "Escape", "HVBG", "BKG", "· © GeoBasis-DE /", "CC BY 4.0", "Sprache / Language", "Deutsch", "English", "virtual-oberems@jast-bytes.de"}
STRING = re.compile(r"'((?:[^'\\]|\\.)*)'")


class Page(html.parser.HTMLParser):
    """Texts of index.html as the walker in it finds them, and the paragraphs of #credits"""
    def __init__(self):
        super().__init__()
        self.texts, self.skip, self.credits, self.p = [], None, False, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.credits |= a.get("id") == "credits"
        self.p = self.p or self.credits and tag == "p"
        if tag in ("script", "style"):
            self.skip = tag
        self.texts += [a[k] for k in ("aria-label", "placeholder", "alt") if a.get(k)]
        if tag == "meta" and a.get("name") == "description":
            self.texts.append(a["content"])

    def handle_endtag(self, tag):
        self.skip = None if tag == self.skip else self.skip
        self.p = self.p and tag != "p"

    def handle_data(self, data):
        if not self.skip and not self.p and re.search(r"[^\W\d_]", data):
            self.texts.append(data.strip())


def first_args(code):
    """First argument of every call of tr()"""
    for m in re.finditer(r"(?<![\w.])tr\(", code):
        i = start = m.end(); depth = 0
        while depth or code[i] not in ",)":
            if code[i] == "'":
                i = STRING.match(code, i).end(); continue
            depth += (code[i] in "([{") - (code[i] in ")]}"); i += 1
        yield code[start:i]


bad = []
read = subprocess.run(["node", "-e", "const s = require('fs').readFileSync(process.argv[1], 'utf8'); console.log(JSON.stringify(new Function(s + ';return [EN, EN_CREDITS]')()))", str(GAME / "en.js")], capture_output=True, text=True, check=True, encoding="utf-8")
EN, EN_CREDITS = json.loads(read.stdout)
index = (GAME / "index.html").read_text(encoding="utf-8"); source = index
page = Page(); page.feed(index); used = set(page.texts)
for f in sorted(GAME.glob("*.js")):
    if f.name not in ("en.js", "three-r188.js"):
        source += f.read_text(encoding="utf-8")
for arg in first_args(source):
    used |= {s for s in STRING.findall(re.sub(r"[!=]==? '[^']*'", "", arg)) if s}
bad += [f"not in en.js: {t}" for t in sorted(used - EN.keys() - SAME)]
bad += [f"not used any more: {t}" for t in EN if t not in used and f"'{t}'" not in source and not re.search(rf"\b{re.escape(t)}: ", source)]  # planets and places of the benchmark are names of fields
keys = [m for line in (GAME / "en.js").read_text(encoding="utf-8").split("const EN_CREDITS")[0].splitlines() if line.startswith("  '") for m in re.findall(r"(?:^  |, )'((?:[^'\\]|\\.)*)': '", line)]
bad += [f"twice in en.js: {t}" for t, n in collections.Counter(keys).items() if n > 1]
holes = lambda s: sorted(re.findall(r"\{\d\}", s))
bad += [f"other placeholders: {t}" for t, e in EN.items() if holes(t) != holes(e)]
paragraphs = lambda s: re.findall(r"<p>.*?</p>", s, re.S); links = lambda s: [re.sub(r"/deed\.(de|en)$|(?<=docs\.github\.com/)(de|en)(?=/)", "", u) for u in re.findall(r'href="([^"]+)"', s)]
de, en = paragraphs(index[index.index('id="credits"'):]), paragraphs(EN_CREDITS)
if len(de) != len(en):
    bad.append(f"sources: {len(de)} paragraphs in German, {len(en)} in English")
bad += [f"sources: other links in {a[:80]}" for a, b in zip(de, en) if links(a) != links(b)]
print("\n".join(bad + [f"{len(EN)} English texts, {len(bad)} errors"]))
sys.exit(bool(bad))
