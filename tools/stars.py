#!/usr/bin/env python3
"""Rebuilds the STARS array in game/stars.js from d3-celestial (npm pack d3-celestial, then pass data/stars.6.json)."""
import json, re, sys

feats = json.load(open(sys.argv[1]))["features"]
stars = [(f["geometry"]["coordinates"], f["properties"]["mag"], float(f["properties"]["bv"] or .5)) for f in feats]
stars = sorted((s for s in stars if s[1] <= 5.2 and s[0][1] > -41), key=lambda s: s[1])
flat = [v for (ra, de), mag, bv in stars for v in (round(ra % 360 * 100), round(de * 100), round(mag * 100), round(bv * 100))]
path = "game/stars.js"
src = open(path).read()
new = re.sub(r"const STARS = \[[^\]]*\];", "const STARS = [" + ",".join(map(str, flat)) + "];", src, count=1)
open(path, "w").write(new)
print(len(stars), "stars")
