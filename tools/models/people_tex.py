#!/usr/bin/env python3
"""Pictures of the villagers: body, head and hair of a Rocketbox avatar on one sheet -> game/people<N>.webp
python3 people_tex.py <Rocketbox checkout> <out dir>      needs: pip install pillow numpy scipy"""
import pathlib, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_closing, binary_dilation, binary_opening, gaussian_filter

src, out = map(pathlib.Path, sys.argv[1:3])
WHO = re.findall(r"'((?:Adults|Professions)/\w+)'", (pathlib.Path(__file__).parent / "people.mjs").read_text().split("WHO = [")[1].split("]")[0])
FONT = "LiberationSans-Bold.ttf"
YEL, SIL = (208, 228, 44), (176, 182, 186)


def fill(a, bad, good, r):
    """Paints over the pixels in `bad` with the colour of the `good` ones around them"""
    w = gaussian_filter(good.astype(float), r) + 1e-6
    f = np.stack([gaussian_filter(a[..., k] * good, r) / w for k in range(3)], -1) + np.random.default_rng(1).normal(0, 2.5, a.shape[:2])[..., None]
    m = gaussian_filter(bad.astype(float), 1.5)[..., None]
    a[:] = a * (1 - m) + f * m


def turnout(im):
    """Clothes of the uniforms (2048 px) as the fire brigades of Glashütten wear them: no chevrons and badges, yellow-silver-yellow stripes along the body and around hem, arms and legs, yellow label on the back"""
    a = np.asarray(im.convert("RGB")).astype(float)
    lum, y = a.mean(-1), np.arange(2048)[:, None]
    cloth = (a[..., 2] > a[..., 0] + 8) & (lum < 75) & (lum > 14)
    old = (lum > 72) | (a[..., 0] > a[..., 2] + 45)
    old &= y < 1775
    old[660:835, 900:1140] = False  # the shirt in the collar
    fill(a, binary_dilation(old, iterations=7), cloth & ~binary_dilation(old, iterations=9), 28)
    im = Image.fromarray(a.clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)

    def stripe(x0, y0, x1, y1):
        d.rectangle((x0, y0, x1, y1), YEL)
        t = 27
        d.rectangle((x0 + t, y0, x1 - t, y1) if y1 - y0 > x1 - x0 else (x0, y0 + t, x1, y1 - t), SIL)
    for x in (850, 1110):
        stripe(x, 110, x + 88, 400); stripe(x, 1010, x + 88, 1320)  # back (upside down), front
    stripe(676, 60, 1376, 148); stripe(672, 1290, 1378, 1378)
    for x in (0, 1440):
        stripe(x, 1330, x + 608, 1410); stripe(x, 1570, x + 608, 1650)
    for x in (0, 1464):
        stripe(x, 700, x + 584, 788)
    q = Image.new("RGB", (400, 136), YEL); e = ImageDraw.Draw(q); e.rectangle((3, 3, 396, 132), outline="#22261c", width=4)
    e.text((200, 50), "FEUERWEHR", "#14160f", ImageFont.truetype(FONT, 58), "mm"); e.text((200, 104), "GEMEINDE GLASHÜTTEN", "#14160f", ImageFont.truetype(FONT, 31), "mm")
    im.paste(q.rotate(180), (824, 440))
    return im


def helmet(im):
    """Plain light shell, without the American badge"""
    a = np.asarray(im.convert("RGB")).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]; y, x = np.mgrid[:1024, :1024]
    shell = (y > 640) & (x < 930) & ~((x > 740) & (y > 840)); good = shell & (abs(r - g) < 14) & (r - b > 22) & (r > 150)
    bad = shell & (r > np.where(y > 740, 20, 60)) & ~good & binary_dilation(good, iterations=60)
    fill(a, binary_dilation(bad, iterations=3) & shell & (r > 20), good & ~binary_dilation(bad, iterations=4), 14)
    return Image.fromarray(a.clip(0, 255).astype("uint8"))


def german(part, im, who):
    if part == "helmet":
        return helmet(im)
    if part == "opacity":  # the panes become holes, one draw call has no half-transparent parts
        im.putalpha(im.getchannel("A").point(lambda a: 255 if a > 235 else 0))
    if part == "body":
        man = Image.open(next((src / "Assets/Avatars/Professions/Fire_Male_05/Textures").glob("*_body_color.tga"))); new = turnout(man)
        if "_Male_" not in who:  # same clothes with the breathing apparatus on top: what differs from the man's picture stays
            own = np.abs(np.asarray(im.convert("RGB")).astype(int) - np.asarray(man.convert("RGB"))).max(-1) > 12
            own = binary_closing(binary_opening(own, iterations=2), iterations=4); own[1450:1775, :90] = own[1450:1775, -90:] = False  # white cuffs of the original
            new.paste(im.convert("RGB"), (0, 0), Image.fromarray((own * 255).astype("uint8")))
        return new
    return im


VILLAGER = (("body", (0, 0, 1024, 1024)), ("head", (1024, 0, 512, 512)), ("opacity", (1024, 512, 512, 512)))  # same places as `cell` in people.mjs
SUIT = (("body", (0, 0, 1024, 1024)), ("helmet", (1024, 0, 512, 512)), ("head", (1024, 512, 256, 256)), ("opacity", (1280, 512, 192, 256)), ("flashlight", (1472, 512, 64, 64)), ("mask", (1024, 768, 512, 256)))  # `CELL`
for n, who in enumerate(WHO):
    suit = "/Fire_" in who
    sheet = Image.new("RGBA", (1536, 1024), (60, 50, 45, 255))
    for part, box in SUIT if suit else VILLAGER:
        for f in (src / "Assets/Avatars" / who / "Textures").glob(f"*_{part}_color.tga"):
            im = Image.open(f)
            im = im.convert("RGBA" if part == "opacity" else "RGB").convert("RGBA")
            if suit:
                im = german(part, im, who).convert("RGBA")
            im = im.resize(box[2:], Image.LANCZOS)
            sheet.paste(im, box[:2])
    sheet.save(out / f"people{n}.webp", quality=78, method=6, alpha_quality=70, exact=True)
    print(n, who, (out / f"people{n}.webp").stat().st_size)
