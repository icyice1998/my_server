"""THE HUNT: a neutrophil follows a bacterium's chemical trail and swallows it.
NumPy-only renderer; sound comes from sound.py on the same timeline (EVENTS).

python3 film.py stills 0.5,4,7,11,13.5 [W]   -> stills.png
python3 film.py render W out.mp4             -> picture only (sound.py mixes)
"""
import math, subprocess, sys
import numpy as np
from multiprocessing import Pool

T, FPS = 15.0, 30
ASPECT = 16 / 9
rng0 = np.random.default_rng(7)


def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lerp(a, b, u): return a + (b - a) * u


# ---------------- story timeline (all positions in units: screen height = 1) ----------------
SENSE, SQUEEZE, FLEE, GRAB, CLOSE, SWALLOW, DONE = 3.0, 6.4, 7.6, 10.2, 11.4, 12.4, 14.0


def bact(t):
    """Bacterium position, heading. Drifts, then flees when the cell gets close."""
    x = 0.38 + 0.05 * t + 0.012 * math.sin(t * 2.1)
    y = 0.56 + 0.025 * math.sin(t * 1.3)
    if t > FLEE:
        u = ss(FLEE, GRAB, t)
        x = lerp(0.38 + 0.05 * FLEE, 0.62, u) + 0.01 * math.sin(t * 9)
        y = lerp(0.56 + 0.025 * math.sin(FLEE * 1.3), 0.42, u)
    if t > GRAB:  # held by the cell
        x, y = 0.62 + 0.01 * math.sin(GRAB * 9), 0.42
        x += 0.006 * math.sin(t * 23) * (1 - ss(CLOSE, SWALLOW, t))
    if t > SWALLOW:  # carried along inside the cell
        x += neut(t)[0] - neut(SWALLOW)[0]; y += neut(t)[1] - neut(SWALLOW)[1]
    head = math.atan2(0.012 * math.cos(t * 2.1) * 2.1 * 0.05 + 0.0, 1) + 0.25 * math.sin(t * 1.7)
    if t > FLEE: head = math.atan2(-0.14, -0.05) + 0.3 * math.sin(t * 7) * (1 - ss(GRAB, CLOSE, t))
    return x, y, head


# neutrophil body path: rests off right, then lurches toward the bacterium
NPATH = [(0.0, (1.80, 0.62)), (SENSE, (1.76, 0.62)), (SQUEEZE, (1.22, 0.55)), (FLEE, (1.05, 0.50)),
         (GRAB, (0.86, 0.45)), (CLOSE, (0.80, 0.44)), (SWALLOW, (0.66, 0.42)), (DONE, (0.67, 0.42)), (T, (0.74, 0.43))]


def neut(t):
    for (t0, p0), (t1, p1) in zip(NPATH, NPATH[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            if SENSE <= t0 < GRAB:  # crawling lurches: surge, pause, surge
                u = u + 0.06 * math.sin(2 * math.pi * u * (t1 - t0) * 1.1) / (1 + (t1 - t0))
            u = ss(0, 1, u) if t0 >= GRAB else min(1, max(0, u))
            return lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u)
    return NPATH[-1][1]


def lurch_phase(t):
    return (t - SENSE) * 1.1 if SENSE < t < GRAB else 0.0


# red cells: drift with the flow (left to right), pushed aside by the neutrophil
RBC = [dict(x=rng0.uniform(-0.2, ASPECT + 0.2), y=rng0.uniform(0.05, 0.95), r=rng0.uniform(0.07, 0.095),
            a=rng0.uniform(0, 6.28), sp=rng0.uniform(0.012, 0.03), tilt=rng0.uniform(0.55, 1.0),
            spin=rng0.uniform(-0.3, 0.3), z=rng0.uniform(0, 1)) for _ in range(15)]
RBC[0].update(x=1.38, y=0.36, r=0.09, sp=0.004)  # the pair it squeezes between
RBC[1].update(x=1.32, y=0.73, r=0.092, sp=0.004)


def rbc_state(c, t):
    x = (c["x"] + c["sp"] * t + 0.3) % (ASPECT + 0.6) - 0.3
    y = c["y"] + 0.01 * math.sin(t * 0.7 + c["a"])
    nx, ny = neut(t)
    dx, dy = x - nx, y - ny
    d = math.hypot(dx, dy) + 1e-6
    reach = 0.13 + c["r"] * 0.9
    if d < reach:  # contact: the cell shoves it aside
        push = (reach - d)
        x += dx / d * push; y += dy / d * push
    return x, y, c["a"] + c["spin"] * t, c["tilt"], c["r"]


# chemical signal puffs: emitted from the bacterium, diffuse, die when it is swallowed
FLOW = 0.11  # plasma flow, units/s, carries the trail to the right
EMIT = np.arange(-12.5, SWALLOW, 0.05)
PUFF = [dict(t0=te, vx=FLOW + rng0.normal(0, 0.012), vy=rng0.normal(0, 0.012), life=rng0.uniform(15, 18)) for te in EMIT]
for p in PUFF:
    p["x0"], p["y0"], _ = bact(p["t0"])

EVENTS = dict(SENSE=SENSE, SQUEEZE=SQUEEZE, FLEE=FLEE, GRAB=GRAB, CLOSE=CLOSE, SWALLOW=SWALLOW, DONE=DONE)


# ---------------- rendering ----------------
def camera(t):
    """zoom, centre (units). Slow push toward the struggle."""
    z = 1.0 + 0.35 * ss(FLEE, SWALLOW + 0.6, t) + 0.01 * t
    cx = lerp(ASPECT / 2, 0.72, ss(SQUEEZE, GRAB, t))
    cy = lerp(0.5, 0.45, ss(SQUEEZE, GRAB, t))
    return z, cx, cy


def frame(args):
    t, Wpx = args
    Hpx = int(round(Wpx / ASPECT))
    z, cx, cy = camera(t)
    sx = np.linspace(-ASPECT / 2, ASPECT / 2, Wpx, dtype=np.float32)
    sy = np.linspace(-0.5, 0.5, Hpx, dtype=np.float32)
    X, Y = np.meshgrid(cx + sx / z, cy + sy / z)
    px = 1.0 / (Hpx * z)  # one pixel in units

    # plasma: warm amber, slow flowing texture
    g = 0.5 + 0.5 * np.sin(X * 3.1 + t * 0.25 + np.sin(Y * 4.0 + t * 0.2) * 1.4) * np.sin(Y * 2.3 - t * 0.15)
    img = np.empty((Hpx, Wpx, 3), np.float32)
    img[..., 0] = 0.42 + 0.10 * g
    img[..., 1] = 0.20 + 0.06 * g
    img[..., 2] = 0.10 + 0.03 * g
    vign = 1 - 0.55 * ((sx[None, :] / ASPECT * 2) ** 2 * 0.6 + (sy[:, None] * 2) ** 2 * 0.8)
    img *= vign[..., None]

    ALL = (slice(None), slice(None))

    def over(col, a, sl=ALL):
        a = np.clip(a, 0, 1)[..., None]
        img[sl] = img[sl] * (1 - a) + np.asarray(col, np.float32) * a

    def win(x, y, rad):
        c = int((x - cx) * z * Hpx + Wpx / 2); r = int((y - cy) * z * Hpx + Hpx / 2); k = int(rad * z * Hpx) + 2
        sl = (slice(max(0, r - k), max(0, min(Hpx, r + k))), slice(max(0, c - k), max(0, min(Wpx, c + k))))
        return sl, X[sl], Y[sl]

    # signals (green glow, additive)
    glow = np.zeros((Hpx, Wpx), np.float32)
    fade_all = 1 - ss(SWALLOW, DONE, t)
    for p in PUFF:
        age = t - p["t0"]
        if age < 0 or age > p["life"]: continue
        x = p["x0"] + p["vx"] * age; y = p["y0"] + p["vy"] * age + 0.01 * math.sin(age * 0.9 + p["t0"])
        s = 0.005 + 0.011 * age / p["life"]
        a = 0.30 * (1 - (age / p["life"]) ** 3) * min(1, age * 4) * fade_all
        sl, x_, y_ = win(x, y, s * 3.5)
        if x_.size: glow[sl] += a * np.exp(-((x_ - x) ** 2 + (y_ - y) ** 2) / (2 * s * s))
    img[..., 0] += 0.25 * glow; img[..., 1] += 0.75 * glow; img[..., 2] += 0.35 * glow

    # red cells (far ones first, a little blurred and darker)
    for c in sorted(RBC, key=lambda c: c["z"]):
        x, y, a, tilt, r = rbc_state(c, t)
        sl, X_, Y_ = win(x, y, r * 1.1)
        if not X_.size: continue
        ca, sa = math.cos(a), math.sin(a)
        u = ((X_ - x) * ca + (Y_ - y) * sa) / r
        v = (-(X_ - x) * sa + (Y_ - y) * ca) / (r * tilt)
        d = np.sqrt(u * u + v * v)
        edge = ss(1.0 + px / r * 2.5, 1.0 - px / r * 2.5, d)
        dimple = np.exp(-(d / 0.45) ** 2)
        k = 0.65 + 0.35 * c["z"]
        rim = ss(0.6, 0.95, d) * (1 - ss(0.95, 1.0, d))
        col = np.stack([0.78 - 0.22 * dimple + 0.12 * rim, 0.12 + 0.05 * rim, 0.10 + 0.04 * rim], -1) * k
        a_ = edge * (0.92 - 0.25 * dimple)
        img[sl] = img[sl] * (1 - a_[..., None]) + col * a_[..., None]

    # neutrophil: metaball body + pseudopods
    nx, ny = neut(t)
    bx, by, bh = bact(t)
    tx, ty = (bx, by) if t > SENSE else (nx - 0.3, ny)
    dx, dy = tx - nx, ty - ny
    dd = math.hypot(dx, dy) + 1e-6
    ux, uy = dx / dd, dy / dd
    balls = [(nx, ny, 0.105 + 0.006 * math.sin(t * 1.3))]
    pol = ss(SENSE, SENSE + 0.8, t)
    ext = (0.06 + 0.03 * math.sin(2 * math.pi * lurch_phase(t))) * (1 - ss(GRAB - 0.8, GRAB - 0.2, t)) + 0.01
    balls.append((nx + ux * (0.07 + ext) * pol, ny + uy * (0.07 + ext) * pol, 0.06 * pol + 1e-4))
    balls.append((nx - ux * 0.07 * pol, ny - uy * 0.07 * pol, 0.07))  # trailing uropod
    if t > GRAB - 0.6:  # two arms reach around the bacterium and close behind it
        k = ss(GRAB - 0.6, CLOSE, t)
        base = math.atan2(-uy, -ux)
        for side in (-1, 1):
            # arms start on the cell's side of the bacterium and sweep round to meet behind it
            n = 14
            for j in range(n):
                f = j / (n - 1)
                ang = base + side * (0.35 + 2.55 * k * f)
                rad = lerp(0.016, 0.009, f) * ss(0, 0.2, k * 1.4 - f * 0.45)
                rr = lerp(0.10, 0.085, f)
                balls.append((bx + math.cos(ang) * rr, by + math.sin(ang) * rr, rad + 1e-4))
    bxs = [b[0] for b in balls]; bys = [b[1] for b in balls]
    NB, XN, YN = win((min(bxs) + max(bxs)) / 2, (min(bys) + max(bys)) / 2,
                     max(max(bxs) - min(bxs), max(bys) - min(bys)) / 2 + 0.2)
    F = np.zeros_like(XN)
    for (x, y, r) in balls:
        F += r * r / ((XN - x) ** 2 + (YN - y) ** 2 + 1e-6)
    body = ss(0.92, 1.08, F)
    rim = ss(0.92, 1.0, F) * (1 - ss(1.0, 1.25, F))
    over((0.82, 0.86, 0.88), body * 0.32, NB)        # translucent cytoplasm
    over((0.97, 0.98, 1.0), rim * 0.85, NB)           # thin bright membrane

    # phagosome: a membrane bubble around the prey once the arms have closed
    if t > CLOSE - 0.2:
        k = ss(CLOSE - 0.2, CLOSE + 0.6, t)
        pr = lerp(0.085, 0.05, ss(CLOSE, SWALLOW + 0.8, t))
        sl, X_, Y_ = win(bx, by, pr + 0.02)
        dph = np.sqrt((X_ - bx) ** 2 + (Y_ - by) ** 2)
        ring = np.exp(-((dph - pr) / 0.0035) ** 2)
        over((0.98, 0.98, 1.0), ring * 0.75 * k * (1 - ss(DONE - 0.3, T, t) * 0.7), sl)
        over((0.30, 0.18, 0.10), (dph < pr) * 0.18 * k, sl)

    # granules: drift inside the cell
    gr = np.random.default_rng(3)
    for i in range(70):
        a0, r0 = gr.uniform(0, 6.28), math.sqrt(gr.uniform(0, 1)) * 0.11
        a1 = a0 + t * gr.uniform(-0.6, 0.6)
        gx, gy = nx + math.cos(a1) * r0 + ux * 0.02 * pol, ny + math.sin(a1) * r0 * 0.9
        s = 0.0045
        sl, X_, Y_ = win(gx, gy, s * 3)
        if not X_.size: continue
        d2 = (X_ - gx) ** 2 + (Y_ - gy) ** 2
        over((0.86, 0.70, 0.86), 0.6 * np.exp(-d2 / (2 * s * s)), sl)

    # multi-lobed nucleus, lagging behind the leading edge
    lob = [(-0.052, -0.012), (-0.004, 0.030), (0.048, 0.002)]
    pts = []
    for i, (ox, oy) in enumerate(lob):
        pts.append((nx - ux * 0.025 + ox + 0.004 * math.sin(t * 1.7 + i), ny + oy + 0.004 * math.cos(t * 1.3 + i)))
    sl, X_, Y_ = win(nx, ny, 0.13)
    NF = np.zeros_like(X_)
    for (lx, ly) in pts:
        NF += 0.016 ** 2 / ((X_ - lx) ** 2 + (Y_ - ly) ** 2 + 1e-6)
    for (ax, ay), (cx2, cy2) in zip(pts, pts[1:]):  # thin chromatin bridges between lobes
        for k in (0.33, 0.5, 0.67):
            NF += 0.0055 ** 2 / ((X_ - lerp(ax, cx2, k)) ** 2 + (Y_ - lerp(ay, cy2, k)) ** 2 + 1e-6)
    over((0.40, 0.22, 0.60), ss(0.95, 1.2, NF) * 0.9, sl)

    # bacterium: capsule + whipping flagellum (drawn inside the cell once swallowed, fading)
    alive = 1 - ss(SWALLOW, DONE - 0.4, t)
    inside = ss(GRAB, CLOSE, t)
    if alive > 0.01:
        hc, hs = math.cos(bh), math.sin(bh)
        L, R = 0.032, 0.014 * (1 - 0.35 * ss(SWALLOW, DONE, t))
        sl, X_, Y_ = win(bx, by, L + R + 0.01)
        qx, qy = X_ - bx, Y_ - by
        along = np.clip(qx * hc + qy * hs, -L, L)
        dcap = np.sqrt((qx - along * hc) ** 2 + (qy - along * hs) ** 2)
        a = ss(R + px * 1.5, R - px * 1.5, dcap) * alive * (1 - 0.4 * inside)
        over((0.62, 0.86, 0.30), a, sl)
        over((0.86, 1.0, 0.55), a * ss(R * 0.9, 0.0, dcap) * 0.5, sl)
        # flagellum: sample a wave behind the tail
        freq = 18 if t < FLEE else 34
        for k in range(26):
            s_ = k / 25
            ox = -L - s_ * 0.075
            oy = 0.011 * math.sin(freq * t - s_ * 9) * s_
            fx, fy = bx + ox * hc - oy * hs, by + ox * hs + oy * hc
            sl, X_, Y_ = win(fx, fy, 0.01)
            if not X_.size: continue
            d2 = (X_ - fx) ** 2 + (Y_ - fy) ** 2
            over((0.55, 0.78, 0.30), np.exp(-d2 / (2 * (0.0028) ** 2)) * 0.9 * alive * (1 - inside), sl)
    # digestion: green flecks scattering inside the cell, fading
    if SWALLOW < t < DONE + 0.5:
        k = ss(SWALLOW, DONE, t)
        fr = np.random.default_rng(11)
        for i in range(18):
            ang, sp = fr.uniform(0, 6.28), fr.uniform(0.01, 0.05)
            fx, fy = bx + math.cos(ang) * sp * k, by + math.sin(ang) * sp * k
            sl, X_, Y_ = win(fx, fy, 0.014)
            if not X_.size: continue
            d2 = (X_ - fx) ** 2 + (Y_ - fy) ** 2
            img[sl + (1,)] += 0.5 * (1 - k) * np.exp(-d2 / (2 * 0.004 ** 2)) * ss(SWALLOW, SWALLOW + 0.2, t)

    # gentle grain + tone
    img += (np.random.default_rng(int(t * FPS)).standard_normal((Hpx, Wpx, 1)).astype(np.float32) * 0.012)
    img = np.clip(img, 0, 1) ** (1 / 1.1)
    return (img * 255).astype(np.uint8).tobytes()


def stills(ts, W=960):
    from PIL import Image
    H = int(round(W / ASPECT))
    with Pool(4) as p: frames = p.map(frame, [(t, W) for t in ts])
    cols = 3
    sheet = Image.new("RGB", (cols * W, math.ceil(len(ts) / cols) * H), (0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(Image.frombytes("RGB", (W, H), f), ((i % cols) * W, (i // cols) * H))
    sheet.save("stills.png"); print("stills.png")


def render(W, out):
    H = int(round(W / ASPECT))
    n = int(T * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                           "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out],
                          stdin=subprocess.PIPE)
    with Pool(4) as p:
        for i, f in enumerate(p.imap(frame, [(k / FPS, W) for k in range(n)], chunksize=4)):
            ff.stdin.write(f)
            if i % 90 == 0: print(f"{i}/{n}", flush=True)
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        stills([float(x) for x in sys.argv[2].split(",")], int(sys.argv[3]) if len(sys.argv) > 3 else 960)
    else:
        render(int(sys.argv[2]), sys.argv[3])
