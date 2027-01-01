#!/usr/bin/env python3
"""Builds game/sounds.bin from free recordings: downloads them into tools/sounds/raw, cuts, cleans and levels them. Usage: make sounds

make sounds ONLY="burst rocket" builds only these and takes the others from the file that is there, so they stay as they are.

Sources: Freesound by way of the data set FSD50K (f + number of the sound at freesound.org), iNaturalist (i + number of the sound, with its ending) and Wikimedia Commons (w + name of the file).
Who recorded what stands in CREDITS.md, a new source has to be added there, in game/index.html, game/en.js and REUSE.toml. Needs ffmpeg, numpy and scipy.

sounds.bin: uint32 length of the header, header as JSON { name: [[start, bytes, seconds of the loop or 0], ...] }, then one MP3 after the other.
A loop holds .3 s of its start again behind its end. So it can be played from .1 s to .1 s + its length, however much silence the MP3 decoder adds in front.
"""
import json, pathlib, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.ndimage import uniform_filter, uniform_filter1d
from scipy.signal import butter, istft, sosfiltfilt, stft

HERE = pathlib.Path(__file__).parent; RAW = HERE / "raw"; RATE = 32000
FSD = "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/{}/{}.wav"
COMMONS = {"wWWS-Fireenginesiren.ogg": "https://upload.wikimedia.org/wikipedia/commons/4/47/WWS_Fireenginesiren.ogg", "wDe-hallo.ogg": "https://upload.wikimedia.org/wikipedia/commons/8/87/De-hallo.ogg"}
EVAL = {"f97605", "f178889", "f276279", "f240476"}  # these are in the second part of FSD50K

# name: (from Hz, to Hz, options, (source, from s, to s), ...). Options: L = loop, C = clean the background noise, S = keep the course of the loudness in a loop. A fourth number is the length of the loop, for a rhythm that must not stumble
SOUNDS = {
    # vehicles. idle, mid, high: the same four-cylinder diesel at about 830, 2010 and 2550 turns a minute
    "idle": (20, 6000, "L", ("f401552", 0, 3.1)),
    "mid": (20, 6000, "L", ("f401555", 0, 2.8)),
    "high": (20, 7000, "L", ("f401551", 0, 2)),
    "diesel": (20, 5000, "L", ("f268526", 1, 6)),
    "tractor": (20, 5000, "L", ("f162188", .6, 5.8)),
    "tyre": (60, 8000, "L", ("f280204", 6, 12)),
    "gravel": (60, 10000, "L", ("f97605", 9, 15)),
    "skid": (350, 9000, "L", ("f178889", 4.55, 6.15)),
    "horn": (100, 9000, "", ("f164626", .78, 1.6)),
    "siren": (250, 8000, "LS", ("wWWS-Fireenginesiren.ogg", 19, 22.6, 3.2)),
    "door": (30, 10000, "", ("f173009", .25, .8), ("f387981", 2.3, 2.7)),
    "clunk": (60, 10000, "", ("f50697", 0, .7)),
    "bump": (30, 7000, "", ("f332058", 0, .9)),
    "crash": (30, 9000, "", ("f346299", 3.6, 5.2)),
    "jet": (30, 5000, "L", ("f251962", 11, 21)),
    # weather, water, fire
    "wind": (60, 5000, "L", ("f45642", .5, 10.5)),
    "leaves": (300, 11000, "L", ("f368453", 3.6, 8.4)),
    "rain": (100, 12000, "L", ("f392980", 0, 9.6)),
    "thunder": (25, 9000, "", ("f243778", .9, 10), ("f427551", .3, 11), ("f360297", 1, 12)),  # near, further away, far
    "stream": (150, 9000, "L", ("f403048", 0, 9.4)),
    "fountain": (200, 11000, "L", ("f276279", .2, 9)),
    "fire": (60, 11000, "L", ("f378639", 1.5, 11)),
    "roar": (30, 4000, "L", ("f387924", 2, 10)),
    "hose": (150, 11000, "L", ("f340718", .75, 2.9)),
    "hiss": (200, 12000, "", ("f405754", .9, 2.5)),
    "burst": (30, 9000, "", ("f336005", 0, 1), ("f336011", 0, 1.03), ("f336010", 0, 1.35)),
    "rocket": (300, 12000, "", ("f140725", .08, 1.05), ("f349788", .35, 1.05)),  # one whistles, one hisses
    "crackle": (300, 12000, "", ("f349804", 3.3, 5.2)),
    # animals and people
    "blackbird": (1300, 9500, "C", ("i127044.m4a", .4, 4.7), ("i127044.m4a", 7.2, 10.2)),
    "tit": (2500, 9500, "C", ("i162495.mp3", 9.5, 11.8), ("i943957.mp3", .2, 2.5)),
    "sparrow": (1500, 11000, "C", ("i927112.m4a", 1.9, 5.3), ("i927112.m4a", 10.7, 14.6)),
    "finch": (1800, 9500, "C", ("i64403.wav", 2.1, 4.4), ("i23324.wav", 7.9, 10.4)),
    "cuckoo": (380, 1500, "C", ("i709228.m4a", 3, 8)),
    "crow": (600, 9000, "C", ("i1878847.mp3", 0, 2.7), ("i1878847.mp3", 11.3, 13.8)),
    "owl": (500, 2100, "C", ("i433337.wav", 4.3, 11)),
    "sheep": (120, 9000, "C", ("f362283", 4.4, 6.15), ("f266687", .2, 1.3), ("f266687", 4, 4.9)),
    "buzzard": (1500, 8000, "C", ("i1637523.wav", 1.2, 2.6), ("i1597608.m4a", .5, 2.5)),
    "robin": (1700, 11000, "C", ("i1883757.m4a", 7.9, 12), ("i1854675.m4a", 9.2, 11.8)),
    "nuthatch": (1300, 8000, "C", ("i647146.wav", 1.9, 3.5), ("i647146.wav", 4.4, 6.2)),
    "jay": (600, 11000, "C", ("i1758203.mp3", .8, 2.2), ("i822405.wav", 2.5, 4)),
    "kite": (1300, 8000, "C", ("i132659.mp3", 2, 4.3), ("i1564526.wav", 1.22, 3.2)),
    "crane": (450, 5000, "C", ("i1707843.m4a", .8, 4.4), ("i1738814.m4a", 8.8, 12.6)),
    "drum": (400, 4000, "C", ("i367580.wav", 3.4, 4.7), ("i367580.wav", 10.9, 12.2)),
    "cricket": (2500, 12000, "LS", ("i707094.mp3", 1.2, 10.8)),
    "bark": (150, 9000, "C", ("f418155", 6.4, 7.5), ("f418156", 4.75, 5.4), ("f418156", 7.9, 9.2)),
    "meow": (250, 11000, "C", ("f110010", 0, .8), ("f97892", .55, 1.75), ("f97892", 5.9, 7)),
    "purr": (20, 6000, "", ("f401825", 1.5, 5.8)),
    "wings": (200, 11000, "", ("f240476", 0, .75), ("f414671", 0, 1.3)),
    "hello": (80, 10000, "", ("wDe-hallo.ogg", .42, 1.1)),
    # bells and signals
    "bell": (180, 3300, "", ("f57070", 1, 8.5)),
    "note": (800, 12000, "", ("f348911", 0, 1.8)),  # glockenspiel, C7 = 2095 Hz
    "alarm": (300, 12000, "", ("f14262", .1, 2.2)),
}


def fetch(src):
    f = RAW / src
    if not f.exists():
        url = COMMONS.get(src) or (FSD.format("eval" if src in EVAL else "dev", src[1:]) if src[0] == "f" else f"https://static.inaturalist.org/sounds/{src[1:]}")
        subprocess.run(["curl", "-sSLf", "--retry", "5", "--retry-delay", "4", "-m", "90", "-o", f"{f}.part", url], check=True); pathlib.Path(f"{f}.part").rename(f)
    raw = subprocess.run(["ffmpeg", "-v", "fatal", "-nostdin", "-t", "60", "-i", str(f), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return src, np.frombuffer(raw, "<f4").astype(float)


def clean(x):
    """Turns down what is always there at a frequency, by at most 20 dB"""
    n = 1024; _, _, Z = stft(x, RATE, nperseg=n, noverlap=n * 3 // 4); m = uniform_filter(np.abs(Z), (3, 3)); noise = np.percentile(m, 25, axis=1, keepdims=True)
    g = np.clip(1 - 1.8 * noise / (m + 1e-12), .1, 1); return istft(Z * uniform_filter(g, (3, 3)), RATE, nperseg=n, noverlap=n * 3 // 4)[1][:len(x)]


def loop(x, even, turn=0):
    if even:  # no swelling, otherwise one hears it come round
        w = RATE // 2; e = np.sqrt(uniform_filter1d(x * x, w)) + 1e-6; x = x / e * e.mean()
    f = int(RATE * .25) if len(x) < RATE * 4 else int(RATE * .5); head = x[:f]; best = (-2, 0)
    for n in range(*((round((turn - .03) * RATE), round((turn + .03) * RATE)) if turn else (len(x) - f - min(len(x) // 5, RATE * 2), len(x) - f))):  # the length at which the end fits the start best, for engines whole turns
        if n % 3 == 0: r = np.corrcoef(head[::4], x[n:n + f:4])[0, 1]; best = max(best, (r, n))
    r, n = best; a = np.linspace(0, 1, f); y = x[:n].copy(); y[:f] = (head * a + x[n:n + f] * (1 - a)) / np.sqrt(a * a + (1 - a) ** 2 + 2 * max(r, 0) * a * (1 - a))
    return y, r


def level(x, db, top=.9):
    """Same loudness for all, measured where there is something to hear. Peaks are bent, not cut"""
    e = np.sqrt(uniform_filter1d(x * x, RATE // 20)); x = x * 10 ** (db / 20) / np.sqrt((x[e > e.max() * .25] ** 2).mean()); k = .6 * top
    return np.where(np.abs(x) > k, np.sign(x) * (k + (top - k) * np.tanh((np.abs(x) - k) / (top - k))), x)


def main(out, *only):
    RAW.mkdir(exist_ok=True); old = {}
    if only:
        b = pathlib.Path(out).read_bytes(); n = 4 + struct.unpack("<I", b[:4])[0]; old = {k: [(b[n + a:n + a + m], s) for a, m, s in v] for k, v in json.loads(b[4:n]).items() if k not in only}
    with ThreadPoolExecutor(4) as p: src = dict(p.map(fetch, sorted({s[0] for k, v in SOUNDS.items() if k not in old for s in v[3:]})))
    head, body = {}, b""
    for name, (lo, hi, opt, *cuts) in SOUNDS.items():
        head[name] = []
        for mp3, n in old.get(name, ()): head[name].append([len(body), len(mp3), n]); body += mp3
        if name in old: continue
        for s, a, b, *turn in cuts:
            x = src[s]; x = sosfiltfilt(butter(4, [lo, min(hi, RATE * .49)], "band", fs=RATE, output="sos"), x)[int(a * RATE):int(b * RATE)]; r = n = 0
            if "C" in opt: x = clean(x)
            if "L" in opt: x, r = loop(x, "S" not in opt, *turn); n = len(x) / RATE; x = level(x, -20); x = np.concatenate([x, x[:int(.3 * RATE)]])
            else:
                x = level(x, -16); i = int((.004 if name in ("door", "clunk", "bump", "crash", "note", "bell", "alarm", "burst") else .03) * RATE); o = min(len(x) // 3, int(RATE * (3 if name in ("bell", "thunder") else .15)))
                x[:i] *= np.linspace(0, 1, i); x[-o:] *= np.linspace(1, 0, o) ** 2
            mp3 = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "64k", "-map_metadata", "-1", "-f", "mp3", "-"], input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout
            head[name].append([len(body), len(mp3), round(n, 5)]); body += mp3; print(f"{name:10} {s:14} {len(x) / RATE:5.1f} s" + (f"  loop {n:.2f} s, fit {r:.2f}" if n else ""))
    h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); pathlib.Path(out).write_bytes(struct.pack("<I", len(h)) + h + body); print(len(body) // 1024, "KB")


if __name__ == "__main__": main(*sys.argv[1:])
