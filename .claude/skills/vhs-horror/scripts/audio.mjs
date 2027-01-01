// node audio.mjs out/audio.wav  - the whole soundtrack is synthesized, no samples
import fs from 'fs'; import * as T from './timeline.js';
const { B, DUR, ss, clamp, mix, glitch, power } = T, SR = 48000, N = SR * DUR, TAU = 2 * Math.PI;
const L = new Float32Array(N), R = new Float32Array(N), send = new Float32Array(N);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 1073741823.5 - 1;
// add a generator g(t since start, sample) at time t0; pan -1..1; rv = reverb send
const put = (t0, len, g, pan = 0, rv = .3) => { const a = Math.round(t0 * SR), l = Math.cos((pan + 1) * Math.PI / 4) * 1.41, r = Math.sin((pan + 1) * Math.PI / 4) * 1.41;
  for (let i = 0; i < len * SR; i++) { const k = a + i; if (k < 0 || k >= N) continue; const v = g(i / SR, i); L[k] += v * l; R[k] += v * r; send[k] += v * rv; } };
const svf = () => { let lo = 0, bd = 0; return (x, f, q = .7, m = 'lp') => { const F = 2 * Math.sin(Math.PI * Math.min(f, 7500) / SR); let hi; for (let k = 0; k < 2; k++) { hi = x - lo - bd / q; bd += F * hi * .5; lo += F * bd * .5; } return m === 'lp' ? lo : m === 'bp' ? bd : hi; }; };
const env = (t, a, d) => t < a ? t / a : Math.exp(-(t - a) / d);

// --- beds: tape hiss, camcorder motor, room tone, mains hum ---
{ const f1 = svf(), f2 = svf(), f3 = svf(); let hum = 1; put(0, DUR, (_, i) => { const t = i / SR, n = rnd(), blue = T.isBlue(t) ? .4 : 1; hum += (power(t) - hum) * .002;
    return blue * (f1(n, 3800, .6, 'hp') * .008 + f2(n, 150, .8) * .20 + f3(n, 620 + 90 * Math.sin(t * .5), 5, 'bp') * .008 + .004 * Math.sin(TAU * 3150 * t) * .4
      + hum * (.020 * Math.sin(TAU * 100 * t) + .010 * Math.sin(TAU * 200 * t) + .006 * Math.sin(TAU * 400 * t + Math.sin(TAU * 50 * t)))); }, 0, .05); }
// --- lamp flicker crackle and the mains dying ---
for (let f = 27; f < DUR * 30; f++) { const d = power(f / 30) - power((f - 1) / 30); if (Math.abs(d) > .25 && f / 30 < B.end) { const fl = svf(); put(f / 30, .09, t => fl(rnd(), 2600, 2, 'bp') * env(t, .001, .018) * .22 + Math.sin(TAU * 120 * t) * env(t, .002, .03) * .1, .2, .6); } }
const boom = (t0, a = 1, f0 = 62, d = .7) => put(t0, 4, t => Math.tanh(1.8 * Math.sin(TAU * (26 * t + (f0 - 26) * .12 * (1 - Math.exp(-t / .12)))) * env(t, .004, d)) * .55 * a, 0, .35);
boom(B.blackout, .7, 90, .5); { const f = svf(); put(B.blackout, .5, t => f(rnd(), 700, 2) * env(t, .001, .05) * .9, 0, .9); }
// --- footsteps on vinyl, left/right; squelch in the puddles ---
T.stepTimes().forEach((t0, i) => { const f = svf(), g = svf(), run = t0 > B.lights, a = (run ? .8 : .5) * (.8 + .4 * T.hash(i)), w = T.hash(i * 3); put(t0, .3, t => (f(rnd(), 210 + 60 * w, 1.2) * env(t, .004, .035) * 1.9 + g(rnd(), 1500 + 900 * w, 1.6, 'bp') * env(Math.max(0, t - .02), .008, .03) * .16) * a, i % 2 ? .18 : -.18, .35); });
// --- nurse-call bell: detuned two-tone chime through a broken speaker ---
for (let k = 0; B.bell + k * 1.8 < B.night - .3; k++) for (const [o, f, a] of [[0, 784, 1], [.45, 622, .9]]) { const tt = B.bell + k * 1.8 + o; put(tt, 1.6, t => { const w = 1 + .004 * Math.sin(TAU * 5.3 * tt + t * 20) - .012 * k * t; const s = Math.sin(TAU * f * w * t + 1.1 * env(t, .001, .12) * Math.sin(TAU * f * 2.76 * t)) + .35 * Math.sin(TAU * f * 2.01 * t); return Math.tanh(2 * s * env(t, .003, .42)) * .085 * a; }, k ? .25 : .65, 1); }
// --- wheelchair squeak while it turns on its own ---
for (let k = 0; k < 7; k++) { const t0 = 14.15 + k * .36 + .08 * T.hash(k), f = 1150 + 420 * T.hash(k + 4); put(t0, .3, t => Math.sin(TAU * (f * t + 260 * t * t) + 2 * Math.sin(TAU * 71 * t)) * Math.sin(Math.PI * clamp(t / .28)) ** 2 * .05, -.1, .9); }
// --- breathing of the camera operator, faster with fear ---
for (let t0 = 2; t0 < B.end - .6;) { const fear = ss(8, 40, t0), P = mix(3.6, 1.05, fear); if (t0 > 33.4 && t0 < 37.8) { t0 += .5; continue; } // holds the breath
  for (const [o, len, f, a] of [[0, P * .36, 1500, .8], [P * .45, P * .42, 950, 1]]) { const fl = svf(), f2 = svf(); put(t0 + o, len, t => { const e = Math.sin(Math.PI * t / len) ** 1.6, n = rnd(); return (fl(n, f * (1 + .2 * e), 2.2, 'bp') * .07 + f2(n, f * 2.1, 3, 'bp') * .03) * e * a * (.5 + 1.0 * fear); }, 0, .06); } t0 += P; }
// --- heartbeat, from nightshot onward ---
for (let t0 = B.night + 1; t0 < B.lunge + .2;) { const k = ss(B.night, B.lights, t0), a = .18 + .45 * k; for (const [o, v] of [[0, 1], [.17, .7]]) put(t0 + o, .3, t => Math.sin(TAU * (48 * t + 1.6 * (1 - Math.exp(-t / .03)))) * env(t, .006, .07) * a * v, 0, .05); t0 += mix(1.0, .5, k); }
// --- tape damage follows the picture exactly ---
{ const f = svf(), g2 = svf(); let g = 0, tear = 0; put(0, DUR, (_, i) => { const t = i / SR; if (i % 240 === 0) { g = t < B.end ? glitch(t) : 0; tear = T.hash(i / 240) > .5 ? 1 : .35; } if (g < .01) return 0; return (f(rnd(), 1900, .6, 'bp') * .30 + g2(rnd(), 5200, .8, 'bp') * .12 + .05 * Math.sign(Math.sin(TAU * 59.94 * t))) * g * g * tear; }, 0, .12); }
// --- jumps closer: sub hit + detuned string stab ---
const stab = (t0, a, base = 233, len = 2.2) => { const ph = Array.from({ length: 9 }, (_, i) => [base * 2 ** ((i % 3) / 12 + Math.floor(i / 3)) * (1 + .006 * rnd()), 0]), f = svf(); put(t0, len, t => { let s = 0; for (const p of ph) { p[1] = (p[1] + p[0] * (1 + .006 * Math.sin(TAU * 6.5 * t + p[0])) / SR) % 1; s += p[1] * 2 - 1; } return f(s, 900 + 3800 * Math.exp(-t / .3), .9) * env(t, .006, len * .3) * .045 * a; }, 0, .7); };
B.jump.forEach((t0, i) => { boom(t0, .7 + .15 * i); stab(t0, .45 + .25 * i, 196 * 2 ** (i / 12), 1.4); });
// --- rising cluster drone under the stare, then the scare ---
{ const P = [41.2, 43.7, 61.7, 65.4, 87.3, 92.5, 130.8, 138.6].map(f => [f, 0]), f = svf(); put(B.appear, B.end - B.appear, t => { const T0 = t + B.appear, a = .05 * ss(B.appear, 33, T0) + .13 * ss(33, 37.8, T0) * (T0 < B.lights ? 1 : .55) + .12 * ss(40, B.end, T0), up = 1 + .5 * ss(33.5, 37.9, T0) * (T0 < B.lights ? 1 : 0) + .9 * ss(40.5, B.end, T0); let s = 0; for (const p of P) { p[1] = (p[1] + p[0] * up / SR) % 1; s += p[1] * 2 - 1; } return f(s, 260 + 1500 * ss(33, 44, T0), 1.1) * a * .62; }, 0, .3); }
{ const f = svf(); for (const t0 of [35.2, 36.3, 36.9, 37.35]) for (let k = 0; k < 5; k++) put(t0 + k * (.05 + .03 * T.hash(k + t0)), .05, t => f(rnd(), 1700, 5, 'bp') * env(t, .0006, .006) * .9, .1, .5); } // neck bones
boom(B.lights, 1.3, 95, 1.1); stab(B.lights, 1.5, 277, 2.6); boom(B.lunge, .8);
// --- the scream: formant-filtered detuned saws, pitch tearing upward ---
{ const t0 = B.lunge + .25, len = B.end - t0, V = [1, 1.013, 1.498, 2.04].map(m => [m, 0]), F = [svf(), svf(), svf()]; put(t0, len, t => { const k = t / len, f = 340 + 520 * k + 40 * Math.sin(TAU * 27 * t) + 60 * T.vnoise(t * 50); let s = 0; for (const v of V) { v[1] = (v[1] + f * v[0] / SR) % 1; s += v[1] * 2 - 1; } s += rnd() * 1.6; return Math.tanh((F[0](s, 950, 5, 'bp') + F[1](s, 2500, 6, 'bp') * .9 + F[2](s, 3900, 6, 'bp') * .6) * 1.1) * .42 * ss(0, .5, k); }, 0, .25); }
// --- deck mechanics: PLAY clunk, STOP clunk ---
for (const [t0, a] of [[.12, 1], [.3, .6], [B.end + .02, 1.1], [B.end + .2, .6]]) { const f = svf(); put(t0, .2, t => (f(rnd(), 900, 1.4, 'bp') * .5 + Math.sin(TAU * 95 * t) * .5) * env(t, .001, .022) * a, 0, 0); }

// --- corridor reverb: 8-line feedback delay network, hard-cut when the tape stops ---
{ const D = [1687, 1999, 2311, 2741, 3167, 3623, 4127, 4691].map(n => new Float32Array(n)), lp = new Float32Array(8), x = new Float32Array(8);
  for (let i = 0; i < N; i++) { let sum = 0; for (let k = 0; k < 8; k++) { const d = D[k], v = d[i % d.length]; lp[k] += (v - lp[k]) * .42; x[k] = lp[k]; sum += lp[k]; } sum *= .25; const g = i / SR < B.end ? 1 : 0; for (let k = 0; k < 8; k++) D[k][i % D[k].length] = (x[k] - sum) * .87 + send[i] * .5; L[i] += g * (x[0] + x[2] + x[4] + x[6]) * .32; R[i] += g * (x[1] + x[3] + x[5] + x[7]) * .32; } }
// master: cheap-mic band limit, soft clip, normalise
const out = Buffer.alloc(44 + N * 4); let pk = 0; for (const c of [L, R]) { const f = svf(), h = svf(); for (let i = 0; i < N; i++) { c[i] = Math.tanh(f(h(c[i] * 1.35, 28, .7, 'hp'), 7400, .7)); pk = Math.max(pk, Math.abs(c[i])); } }
out.write('RIFF', 0); out.writeUInt32LE(36 + N * 4, 4); out.write('WAVEfmt ', 8); out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20); out.writeUInt16LE(2, 22); out.writeUInt32LE(SR, 24); out.writeUInt32LE(SR * 4, 28); out.writeUInt16LE(4, 32); out.writeUInt16LE(16, 34); out.write('data', 36); out.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { out.writeInt16LE(Math.round(L[i] / pk * 29000), 44 + i * 4); out.writeInt16LE(Math.round(R[i] / pk * 29000), 46 + i * 4); } fs.writeFileSync(process.argv[2], out); console.log('peak before normalise', pk.toFixed(2));
