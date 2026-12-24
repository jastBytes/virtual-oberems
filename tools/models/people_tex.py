#!/usr/bin/env python3
"""Pictures of the villagers: body, head and hair of a Rocketbox avatar on one sheet -> game/people<N>.webp
python3 people_tex.py <Rocketbox checkout> <out dir>      needs: pip install pillow"""
import pathlib, re, sys
from PIL import Image

src, out = map(pathlib.Path, sys.argv[1:3])
WHO = re.findall(r"'((?:Adults|Professions)/\w+)'", (pathlib.Path(__file__).parent / "people.mjs").read_text().split("WHO = [")[1].split("]")[0])
for n, who in enumerate(WHO):
    sheet = Image.new("RGBA", (1536, 1024), (60, 50, 45, 255))
    for part, box in (("body", (0, 0, 1024)), ("head", (1024, 0, 512)), ("opacity", (1024, 512, 512))):  # same places as `cell` in people.mjs
        for f in (src / "Assets/Avatars" / who / "Textures").glob(f"*_{part}_color.tga"):
            im = Image.open(f)
            im = im.convert("RGBA" if part == "opacity" else "RGB").convert("RGBA").resize((box[2], box[2]), Image.LANCZOS)
            sheet.paste(im, box[:2])
    sheet.save(out / f"people{n}.webp", quality=78, method=6, alpha_quality=70, exact=True)
    print(n, who, (out / f"people{n}.webp").stat().st_size)
