"""Synthesized stereo score on the film's clock. Imports timings/positions from film.py.

python3 sound.py score.wav
"""
import math, sys
import numpy as np
import soundfile as sf
import film as F

SR = 48000
N = int(F.T * SR)
t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(5)


def pan_of(x_units, tt):
    z, cx, _ = F.camera(tt)
    sx = (x_units - cx) * z / (F.ASPECT / 2)  # -1 left .. 1 right of screen
    return float(np.clip(sx, -1, 1))


def add(sig, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    a = (pan + 1) * math.pi / 4
    L[i:i + len(sig)] += sig * math.cos(a)
    R[i:i + len(sig)] += sig * math.sin(a)


def env(n, a=0.005, d=0.2):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / d)


def lowpass(x, cut):
    a = math.exp(-2 * math.pi * cut / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):  # short signals only
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y


# 1. bed: plasma drone (low fifth, slow beating) + blood-flow pulse every 0.86 s
drone = (0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 82.6 * t + 0.4 * np.sin(2 * np.pi * 0.11 * t))
         + 0.15 * np.sin(2 * np.pi * 110.3 * t))
tension = 0.6 + 0.4 * np.clip((t - F.SENSE) / (F.GRAB - F.SENSE), 0, 1) - 0.5 * np.clip((t - F.SWALLOW) / 2, 0, 1)
L += drone * 0.05 * tension; R += drone * 0.05 * tension
noise = rng.standard_normal(int(0.5 * SR))
whoosh = lowpass(noise, 260) * np.hanning(len(noise)) * 3
thump = np.sin(2 * np.pi * 48 * np.arange(int(.35 * SR)) / SR) * env(int(.35 * SR), .01, .09)
beat = 0.0
while beat < F.T - 0.3:
    add(whoosh + np.pad(thump, (0, len(whoosh) - len(thump))), beat, 0.0, 0.22)
    beat += 0.86

# 2. signal puffs: soft glassy blips from the bacterium (every 4th puff, pitch wanders)
for k, p in enumerate(F.PUFF):
    if p["t0"] < 0 or k % 5: continue
    f0 = 1800 + 400 * math.sin(k)
    n = int(.12 * SR)
    blip = np.sin(2 * np.pi * f0 * np.arange(n) / SR) * env(n, .004, .03)
    add(blip, p["t0"], pan_of(p["x0"], p["t0"]), 0.05)

# 3. the cell catches the scent: rising two-note chime, panned to the cell
n = int(1.4 * SR)
x = np.arange(n) / SR
chime = (np.sin(2 * np.pi * 660 * x) * env(n, .01, .5) + 0.7 * np.sin(2 * np.pi * 990 * x) * np.roll(env(n, .01, .6), int(.18 * SR)))
add(chime, F.SENSE, pan_of(F.neut(F.SENSE)[0], F.SENSE), 0.18)

# 4. crawling lurches: soft rubbery thumps on each surge
tt = F.SENSE + 0.2
while tt < F.GRAB - 0.5:
    n = int(.25 * SR); x = np.arange(n) / SR
    s = np.sin(2 * np.pi * (90 - 40 * x / .25) * x) * env(n, .015, .07)
    add(s, tt, pan_of(F.neut(tt)[0], tt), 0.35)
    tt += 1 / 1.1

# 5. squeeze between two red cells: stretched squish
n = int(.6 * SR); x = np.arange(n) / SR
sq = np.sin(2 * np.pi * (140 + 120 * np.sin(np.pi * x / .6)) * x) * np.sin(np.pi * x / .6) ** 2
add(sq, F.SQUEEZE - 0.2, pan_of(F.neut(F.SQUEEZE)[0], F.SQUEEZE), 0.22)

# 6. bacterium panics: flagellum ticking accelerates until it is caught
tt, gap = F.FLEE, 0.12
while tt < F.GRAB + 0.3:
    n = int(.02 * SR)
    tick = rng.standard_normal(n) * env(n, .001, .004)
    add(tick, tt, pan_of(F.bact(tt)[0], tt), 0.25)
    tt += gap; gap = max(0.035, gap * 0.93)

# 7. arms close: low swell into a muffled gulp
n = int(1.6 * SR); x = np.arange(n) / SR
swell = np.sin(2 * np.pi * (60 + 25 * x) * x) * np.clip(x / 1.2, 0, 1) ** 2 * (x < 1.2)
gulp = np.sin(2 * np.pi * (180 * np.exp(-x * 5) + 45) * x) * env(n, .005, .25)
add(swell, F.CLOSE - 1.2, pan_of(F.bact(F.CLOSE)[0], F.CLOSE), 0.3)
add(gulp, F.CLOSE, pan_of(F.bact(F.CLOSE)[0], F.CLOSE), 0.55)

# 8. digestion: descending fizz of tiny sparkles, then the drone resolves to a calm fifth
for k in range(40):
    ts = F.SWALLOW + k * 0.04 + rng.uniform(0, .03)
    f0 = 3200 * (1 - k / 55)
    n = int(.05 * SR)
    add(np.sin(2 * np.pi * f0 * np.arange(n) / SR) * env(n, .002, .015), ts, rng.uniform(-.4, .4), 0.05 * (1 - k / 45))
n = int((F.T - F.DONE + 0.2) * SR); x = np.arange(n) / SR
res = (np.sin(2 * np.pi * 220 * x) + 0.6 * np.sin(2 * np.pi * 330 * x)) * np.minimum(1, x / .4) * np.exp(-x / 1.6)
add(res, F.DONE - 0.2, 0.0, 0.08)

mix = np.stack([L, R], 1)
mix[: int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))[:, None]
fade = int(.4 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix *= 0.7 / np.abs(mix).max()
sf.write(sys.argv[1] if len(sys.argv) > 1 else "score.wav", mix.astype(np.float32), SR)
print("score", F.T, "s, peak", float(np.abs(mix).max()))
