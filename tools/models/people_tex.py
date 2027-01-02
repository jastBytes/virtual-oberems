"""Pictures of the Rocketbox avatars, the uniforms repainted: the fire brigades of Glashütten, and the police. Used by blender/people.py"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_closing, binary_dilation, binary_opening, gaussian_filter

FONT = "LiberationSans-Bold.ttf"
YEL, SIL = (208, 228, 44), (176, 182, 186)
# Police: white labels to paint over, panels of the vest, stripes on it, all as x0, y0, x1, y1 on the picture of the body (2048 px); place of the lettering on the back, which is upside down
COP = {"Police_Male_03": dict(old=[(880, 384, 1166, 502), (1195, 1120, 1310, 1190), (600, 1000, 660, 1076), (1410, 1000, 1468, 1076), (270, 20, 345, 900), (1700, 20, 1765, 900)], vest=[(700, 60, 1350, 690), (600, 860, 950, 1606), (1074, 860, 1460, 1606)], text=(1022, 440)),
       "Security_Female_01": dict(old=[(872, 466, 1172, 562), (772, 960, 886, 1022)], vest=[(716, 50, 1330, 690), (680, 770, 926, 1480), (1116, 770, 1400, 1480)], text=(1022, 440))}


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


def police(im, part, who):
    """Dark blue instead of black, yellow vest with reflecting stripes and POLIZEI, no American labels. The cut of the clothes stays, so this is what a German uniform may look like, not a certain one"""
    a = np.asarray(im.convert("RGB")).astype(float); lum = a.mean(-1); q = COP[who]
    def plain(rects):
        bad = np.zeros(lum.shape, bool)
        for x0, y0, x1, y1 in rects: bad[y0:y1, x0:x1] = lum[y0:y1, x0:x1] > 55
        fill(a, binary_dilation(bad, iterations=6), (lum < 60) & (lum > 8) & ~binary_dilation(bad, iterations=8), 24)
    label = lambda w, h, size: (lambda t: (ImageDraw.Draw(t).text((w / 2, h / 2), "POLIZEI", SIL, ImageFont.truetype(FONT, size), "mm"), t)[1])(Image.new("RGB", (w, h), (20, 30, 58)))
    if part == "hat": plain([(1070, 760, 1390, 860)])
    if part == "head" and who == "Police_Male_03": plain([(1100, 1790, 1760, 2000)])
    if part == "body": plain(q["old"])
    cloth = (np.ptp(a, axis=-1) < 30) & (a.mean(-1) < 90); cloth[1700 if part == "body" else 2048:] = False
    if part == "head": cloth[:1060] = False; cloth[:, :420] = False
    if part != "equipment": a = np.where(cloth[..., None], a.mean(-1, keepdims=True) * np.array([.72, .92, 1.5]) + np.array([1, 3, 8]), a)
    if part == "body":
        g = a.mean(-1); y, x = np.mgrid[:2048, :2048]
        for i, (x0, y0, x1, y1) in enumerate(q["vest"]):
            at = np.s_[y0:y1, x0:x1]; k = g[at]; on = (cloth[at]) & (k > 7); f = (k / max(np.median(k[on]), 1)) ** .55
            h = y[at] - y0 if not i else y1 - y[at]; silver = ((h > 60) & (h < 135)) | ((h > 225) & (h < 300)); c = np.where(silver[..., None], np.array(SIL), np.array(YEL)) * np.clip(f, .45, 1.12)[..., None] * .93; a[at] = np.where(on[..., None], c, a[at])
    im = Image.fromarray(a.clip(0, 255).astype("uint8"))
    if part == "body": t = label(390, 112, 78).rotate(180); im.paste(t, (q["text"][0] - 195, q["text"][1] - 56)); im.paste(label(128, 40, 27), (1140, 1118) if who == "Police_Male_03" else (1124, 1000))
    if part == "hat": im.paste(label(270, 74, 56), (1095, 772))
    return im


def german(src, part, im, who):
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


def picture(src, who, part, kind="color"):
    """One picture of an avatar at full size. kind: color, normal, specular. None = there is none"""
    f = max((src / "Assets/Avatars" / who / "Textures").glob(f"*_{part}_{kind}.tga"), default=None)  # one of the policemen has two sets, the mesh uses the second
    if not f:
        return None
    im = Image.open(f).convert("RGBA" if part == "opacity" and kind == "color" else "RGB")
    if who.split("/")[1] in COP and kind == "color":
        return police(im, part, who.split("/")[1])
    return german(src, part, im, who) if "/Fire_" in who and kind == "color" else im
