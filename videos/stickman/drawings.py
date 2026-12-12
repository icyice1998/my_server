"""Reusable line-art builders. Each returns a list of paths (lists of (x, y))."""
import math
from pen import line, poly, rect, arc, circle

# stick figure: (x, feet y), s = scale. Arm/leg targets are relative to shoulder/hip.
POSES = {
    "stand": dict(arms=[(-45, 95), (45, 95)], legs=[(-35, 110), (35, 110)]),
    "point": dict(arms=[(-40, 95), (110, -25)], legs=[(-35, 110), (35, 110)]),
    "walk": dict(arms=[(-50, 75), (55, 70)], legs=[(-55, 108), (50, 108)]),
    "cheer": dict(arms=[(-70, -80), (70, -80)], legs=[(-35, 110), (35, 110)]),
    "hold": dict(arms=[(60, 55), (95, 40)], legs=[(-50, 108), (45, 108)]),
    "shrug": dict(arms=[(-75, -10), (75, -10)], legs=[(-30, 110), (30, 110)]),
}


def stick(x, fy, s=1.0, pose="stand", hat=None, face="smile", flip=False):
    k = -1 if flip else 1
    hr = 34 * s
    hy = fy - 250 * s
    sh, hip = (x, fy - 200 * s), (x, fy - 110 * s)
    P = POSES[pose]
    paths = [circle(x, hy, hr)]
    ex = 11 * s * k
    paths += [circle(x + ex - 9 * s, hy - 4 * s, 2.5 * s, over=0), circle(x + ex + 9 * s, hy - 4 * s, 2.5 * s, over=0)]
    if face == "smile": paths.append(arc(x + ex, hy + 6 * s, 12 * s, 0.3, 2.8))
    elif face == "frown": paths.append(arc(x + ex, hy + 22 * s, 11 * s, 3.5, 5.9))
    elif face == "flat": paths.append(line((x + ex - 9 * s, hy + 14 * s), (x + ex + 9 * s, hy + 14 * s)))
    elif face == "o": paths.append(circle(x + ex, hy + 15 * s, 6 * s, over=0))
    paths.append(line((x, hy + hr), hip))
    for ax, ay in P["arms"]:
        paths.append(line(sh, (sh[0] + ax * s * k, sh[1] + ay * s)))
    for lx, ly in P["legs"]:
        paths.append(line(hip, (hip[0] + lx * s * k, hip[1] + ly * s)))
    top = hy - hr
    if hat == "officer":
        paths += [poly((x - 38 * s, top + 8 * s), (x + 46 * s * k, top + 4 * s)),
                  poly((x - 30 * s, top + 6 * s), (x - 36 * s, top - 18 * s), (x + 36 * s, top - 18 * s), (x + 30 * s, top + 6 * s))]
    elif hat == "helmet":
        paths += [arc(x, top + 18 * s, 44 * s, math.pi, 2 * math.pi, ry=36 * s), line((x - 54 * s, top + 18 * s), (x + 54 * s, top + 18 * s))]
    elif hat == "fedora":
        paths += [line((x - 52 * s, top + 6 * s), (x + 52 * s, top + 6 * s)),
                  poly((x - 30 * s, top + 6 * s), (x - 24 * s, top - 30 * s), (x, top - 22 * s), (x + 24 * s, top - 30 * s), (x + 30 * s, top + 6 * s)),
                  line((x - 28 * s, top - 4 * s), (x + 28 * s, top - 4 * s))]
    elif hat == "police":
        paths += [poly((x - 34 * s, top + 8 * s), (x + 50 * s * k, top + 10 * s)),
                  poly((x - 30 * s, top + 8 * s), (x - 40 * s, top - 22 * s), (x + 40 * s, top - 22 * s), (x + 30 * s, top + 8 * s)),
                  circle(x, top - 8 * s, 6 * s, over=0)]
    return paths


def gun(x, y, s=1.0, drum=True):
    """Generic 1920s submachine-gun outline, muzzle to the right. (x, y) = top-left."""
    P = lambda *pts: [(x + px * s, y + py * s) for px, py in pts]
    paths = [
        P((0, 45), (130, 12), (130, 58), (10, 98), (0, 92), (0, 45)),          # stock
        P((130, 10), (330, 10), (330, 56), (130, 56), (130, 10)),               # receiver
        P((330, 22), (545, 22)), P((330, 44), (545, 44)),                       # barrel
        P((540, 16), (580, 16), (580, 50), (540, 50), (540, 16)),               # compensator
        P((228, 56), (210, 132), (240, 136), (258, 56)),                        # pistol grip
        P((262, 56), (264, 80), (290, 80)),                                     # trigger guard
        P((372, 44), (366, 116), (394, 118), (398, 44)),                        # fore grip
    ]
    paths += [P((345 + 12 * i, 18), (345 + 12 * i, 48)) for i in range(0, 15, 2)]  # cooling fins
    if drum:
        paths.append(circle(x + 318 * s, y + 98 * s, 44 * s))
        paths.append(circle(x + 318 * s, y + 98 * s, 10 * s, over=0))
    return paths


def gear(cx, cy, r=30, teeth=8):
    pts = []
    for i in range(teeth * 4 + 1):
        a = 2 * math.pi * i / (teeth * 4)
        rr = r + (8 if (i % 4) in (1, 2) else 0)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return [pts, circle(cx, cy, r * 0.35, over=0)]


def broom(x, y, s=1.0):
    """Handle from (x, y) down-right; bristles at the bottom."""
    bx, by = x + 120 * s, y + 300 * s
    paths = [line((x, y), (bx, by)),
             poly((bx - 40 * s, by + 5 * s), (bx + 35 * s, by - 20 * s), (bx + 70 * s, by + 70 * s), (bx - 20 * s, by + 95 * s), (bx - 40 * s, by + 5 * s))]
    paths += [line((bx - 30 * s + 18 * s * i, by + 10 * s - 6 * s * i), (bx - 18 * s + 22 * s * i, by + 92 * s - 6 * s * i)) for i in range(1, 5)]
    return paths


def arrow(a, b, bend=0.0, head=22):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    nx, ny = -(b[1] - a[1]), b[0] - a[0]
    c = (mx + nx * bend, my + ny * bend)
    pts = [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
            (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]) for t in [i / 24 for i in range(25)]]
    ang = math.atan2(b[1] - pts[-3][1], b[0] - pts[-3][0])
    hd = [(b[0] - head * math.cos(ang - .45), b[1] - head * math.sin(ang - .45)), b,
          (b[0] - head * math.cos(ang + .45), b[1] - head * math.sin(ang + .45))]
    return [pts, hd]


def clock(cx, cy, r):
    paths = [circle(cx, cy, r)]
    paths += [line((cx + r * .82 * math.cos(a), cy + r * .82 * math.sin(a)), (cx + r * .95 * math.cos(a), cy + r * .95 * math.sin(a)))
              for a in [i * math.pi / 2 for i in range(4)]]
    paths += [line((cx, cy), (cx, cy - r * .7)), line((cx, cy), (cx + r * .45, cy + r * .2))]
    return paths


def xmark(cx, cy, r):
    return [line((cx - r, cy - r), (cx + r, cy + r)), line((cx + r, cy - r), (cx - r, cy + r))]


def factory(x, y, s=1.0):
    P = lambda *pts: [(x + px * s, y + py * s) for px, py in pts]
    return [P((0, 260), (0, 90), (80, 30), (80, 90), (160, 30), (160, 90), (240, 30), (240, 90), (300, 90), (300, 260), (0, 260)),
            P((240, 90), (240, -40), (280, -40), (280, 90)),
            P((250, -60), (240, -90), (270, -110), (255, -140), (285, -165)),
            P((120, 260), (120, 190), (180, 190), (180, 260)),
            P((30, 140), (90, 140), (90, 170), (30, 170), (30, 140)), P((210, 140), (270, 140), (270, 170), (210, 170), (210, 140))]


def crate(x, y, w=110, h=80):
    return [rect(x, y, w, h), line((x, y), (x + w, y + h))]


def trench(y, x0=80, x1=1000, depth=150):
    m0, m1 = x0 + (x1 - x0) * .3, x0 + (x1 - x0) * .7
    paths = [poly((x0, y), (m0, y), (m0 + 30, y + depth), (m1 - 30, y + depth), (m1, y), (x1, y))]
    for bx in (m0 - 70, m0 - 20, m1 + 20, m1 + 70):
        paths.append(arc(bx, y, 26, math.pi, 2 * math.pi, ry=18))
    return paths


def calendar(x, y, w=200, h=200):
    return [rect(x, y, w, h), line((x, y + 50), (x + w, y + 50)),
            line((x + 50, y - 15), (x + 50, y + 15)), line((x + w - 50, y - 15), (x + w - 50, y + 15))]


def num_badge(n, sc, at, x=130, y=290):
    from pen import RED
    sc.draw(circle(x, y, 52), at, color=RED, w=5)
    sc.write(str(n), x, y + 28, 60, at, align="center", color=RED)
