"""B9-style one-pen whiteboard renderer (portrait 1080x1920, 30 fps).

A scene is a list of events. Every drawn path joins one global pen queue per
scene, so only one stroke grows at a time. 'drag' events move an owner group
with a selection box and cursor while the pen waits.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from HersheyFonts import HersheyFonts

W, H, FPS, SS = 1080, 1920, 30, 2
PAPER = (254, 254, 252)
INK, RED, GRAY, SEL = (24, 24, 24), (200, 52, 42), (86, 86, 86), (60, 120, 220)
_font = HersheyFonts(); _font.load_default_font("futural")


# ---------- geometry ----------
def wobble(pts, amp=1.6, seed=0):
    rnd = random.Random(seed)
    ph, fr = rnd.uniform(0, 6.28), rnd.uniform(.012, .02)
    out, d = [], 0.0
    for i, (x, y) in enumerate(pts):
        if i: d += math.dist(pts[i - 1], (x, y))
        out.append((x + amp * math.sin(d * fr + ph), y + amp * math.cos(d * fr * 1.3 + ph)))
    return out


def resample(pts, step=6):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def line(a, b): return [a, b]
def poly(*p, close=False): return list(p) + ([p[0]] if close else [])
def rect(x, y, w, h): return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h), close=True)


def arc(cx, cy, r, a0, a1, n=None, ry=None):
    n = n or max(8, int(abs(a1 - a0) * r / 8))
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + (ry or r) * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def circle(cx, cy, r, start=-1.9, over=0.25, ry=None):
    return arc(cx, cy, r, start, start + 2 * math.pi + over, ry=ry)


def text_strokes(s, x, y, size, align="left"):
    """Hershey single-line glyphs; size = cap height in px; (x, y) = baseline."""
    _font.normalize_rendering(size)
    strokes = [list(st) for st in _font.strokes_for_text(s)]
    if not strokes: return []
    xs = [p[0] for st in strokes for p in st]
    w = max(xs) - min(xs)
    dx = x - (w / 2 if align == "center" else w if align == "right" else 0) - min(xs)
    return [[(px + dx, y - py) for px, py in st] for st in strokes]


def text_width(s, size):
    _font.normalize_rendering(size)
    xs = [p[0] for st in _font.strokes_for_text(s) for p in st]
    return max(xs) - min(xs) if xs else 0


# ---------- scene authoring ----------
class Scene:
    def __init__(self, sid, start, end, captions):
        self.id, self.start, self.end, self.captions = sid, start, end, captions
        self.events, self.sfx = [], []

    def cue(self, i, off=0.0):
        return self.captions[i]["start"] - self.start + off

    def draw(self, paths, at, gid=None, color=INK, w=7.0, speed=1800, lift=0.03, amp=1.6, text=False):
        """Queue paths on the pen. at = earliest start (scene seconds)."""
        if paths and isinstance(paths[0], tuple): paths = [paths]
        for k, p in enumerate(paths):
            pts = resample(wobble(p, amp=0 if len(p) < 2 else amp * (0.5 if text else 1), seed=hash((self.id, len(self.events), k)) & 0xffff), 4)
            self.events.append(dict(kind="stroke", pts=pts, at=at if k == 0 else 0, gid=gid, color=color, w=w,
                                    speed=speed * (0.9 if text else 1), lift=lift if k else 0.08, min_d=0.018 if text else 0.05))

    def write(self, s, x, y, size, at, align="left", color=INK, gid=None, w=None, speed=1700):
        self.draw(text_strokes(s, x, y, size, align), at, gid=gid, color=color, w=w or max(4.5, size / 11), speed=speed, lift=0.012, text=True)

    def drag(self, gid, dx, dy, at, dur=1.0, sfx=True):
        self.events.append(dict(kind="drag", gid=gid, dx=dx, dy=dy, at=at, dur=dur, sfx=sfx))

    def hold(self, at):
        self.events.append(dict(kind="hold", at=at))

    # pen queue -> absolute timings (scene-relative seconds)
    def schedule(self):
        t, ledger = 0.0, []
        for i, e in enumerate(self.events):
            if e["kind"] == "stroke":
                d = max(e["min_d"], length(e["pts"]) / e["speed"])
                e["t0"] = max(t + e["lift"], e["at"]); e["t1"] = e["t0"] + d; t = e["t1"]
                ledger.append(dict(scene=self.id, stroke=f"{self.id}-{i}", gid=e["gid"] or f"g{i}",
                                   start=round(self.start + e["t0"], 3), end=round(self.start + e["t1"], 3)))
            elif e["kind"] == "drag":
                e["t0"] = max(t + 0.1, e["at"]); e["t1"] = e["t0"] + e["dur"] + 0.7; t = e["t1"]
                if e["sfx"]:
                    self.sfx += [("select", self.start + e["t0"] + 0.25), ("drop", self.start + e["t0"] + 0.35 + e["dur"])]
            else:
                t = max(t, e["at"])
        over = t - (self.end - self.start)
        if over > 0: print(f"WARN scene {self.id}: pen overruns by {over:.2f}s")
        return ledger


# ---------- rendering ----------
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def offsets(scene, t):
    off = {}
    for e in scene.events:
        if e["kind"] != "drag" or t < e["t0"] + 0.35: continue
        u = ease((t - e["t0"] - 0.35) / e["dur"])
        ox, oy = off.get(e["gid"], (0, 0))
        off[e["gid"]] = (ox + e["dx"] * u, oy + e["dy"] * u)
    return off


def bbox(scene, gid):
    pts = [p for e in scene.events if e["kind"] == "stroke" and e["gid"] == gid for p in e["pts"]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs) - 18, min(ys) - 18, max(xs) + 18, max(ys) + 18


def stroke(d, pts, w, color):
    s = [(x * SS, y * SS) for x, y in pts]
    n = len(s)
    for i in range(n - 1):
        u = i / max(1, n - 1)
        ww = w * SS * (0.55 + 0.45 * min(1, u * 6, (1 - u) * 6 + 0.3))  # taper at pen-down/up
        d.line([s[i], s[i + 1]], fill=color, width=max(1, int(ww)))
        r = ww / 2
        d.ellipse([s[i + 1][0] - r, s[i + 1][1] - r, s[i + 1][0] + r, s[i + 1][1] + r], fill=color)


def dashed_rect(d, x0, y0, x1, y1):
    for (a, b) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        L = math.dist(a, b); n = int(L / 14)
        for k in range(0, n, 2):
            p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            q = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)
            d.line([(p[0] * SS, p[1] * SS), (q[0] * SS, q[1] * SS)], fill=SEL, width=2 * SS)
    for hx in (x0, (x0 + x1) / 2, x1):
        for hy in (y0, (y0 + y1) / 2, y1):
            if hx == (x0 + x1) / 2 and hy == (y0 + y1) / 2: continue
            d.rectangle([(hx - 6) * SS, (hy - 6) * SS, (hx + 6) * SS, (hy + 6) * SS], fill=(255, 255, 255), outline=SEL, width=2 * SS)


def cursor(d, x, y):
    p = [(0, 0), (0, 34), (9, 26), (16, 41), (22, 38), (15, 24), (27, 24)]
    d.polygon([((x + a) * SS, (y + b) * SS) for a, b in p], fill=(255, 255, 255), outline=(20, 20, 20), width=2 * SS)


def render_frame(scene, t, caption=None, cap_size=50, cap_y=1735):
    img = Image.new("RGB", (W * SS, H * SS), PAPER)
    d = ImageDraw.Draw(img)
    off = offsets(scene, t)
    for e in scene.events:
        if e["kind"] != "stroke" or t < e["t0"]: continue
        pts = e["pts"]
        if t < e["t1"]:
            pts = pts[:max(2, int(len(pts) * (t - e["t0"]) / (e["t1"] - e["t0"])) + 1)]
        ox, oy = off.get(e["gid"], (0, 0))
        stroke(d, [(x + ox, y + oy) for x, y in pts], e["w"], e["color"])
    for e in scene.events:  # selection UI only during drag
        if e["kind"] == "drag" and e["t0"] <= t < e["t1"]:
            x0, y0, x1, y1 = bbox(scene, e["gid"])
            ox, oy = off.get(e["gid"], (0, 0))
            lt = t - e["t0"]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if lt < 0.35:  # cursor travels in, then grabs
                u = ease(lt / 0.3); cursor(d, cx + 160 * (1 - u), cy + 120 * (1 - u))
                if lt > 0.22: dashed_rect(d, x0, y0, x1, y1)
            elif lt < 0.35 + e["dur"] + 0.3:
                dashed_rect(d, x0 + ox, y0 + oy, x1 + ox, y1 + oy); cursor(d, cx + ox, cy + oy)
            else:
                cursor(d, cx + ox + 30 * ease((lt - e["dur"] - 0.65) / 0.3), cy + oy + 40 * ease((lt - e["dur"] - 0.65) / 0.3))
    if caption:  # static gray handwritten caption, one line
        for st in text_strokes(caption, W / 2, cap_y, cap_size, "center"):
            stroke(d, resample(st, 4), 4.2, GRAY)
    return img.resize((W, H), Image.LANCZOS)
