// node audio-bed.mjs out/audio.wav  - story 2, "The bed"
import * as T from './timeline-bed.js'; import { SR, TAU, rnd, put, svf, env, finish } from './synth.mjs';
const { B, DUR, ss, clamp, mix, glitch, power, hash } = T, cut = t => t < B.end;
// tape hiss, motor, room tone, mains hum
{ const f1 = svf(), f2 = svf(); let hum = 1; put(0, DUR, (_, i) => { const t = i / SR, n = rnd(), bl = T.isBlue(t) ? .4 : 1; hum += (power(t) - hum) * .002;
    return bl * (f1(n, 3800, .6, 'hp') * .008 + f2(n, 150, .8) * .20 + hum * (.020 * Math.sin(TAU * 100 * t) + .010 * Math.sin(TAU * 200 * t) + .006 * Math.sin(TAU * 400 * t + Math.sin(TAU * 50 * t)))); }, 0, .05); }
for (let f = 27; f < B.end * 30; f++) if (Math.abs(power(f / 30) - power((f - 1) / 30)) > .3) { const fl = svf(); put(f / 30, .09, t => fl(rnd(), 2600, 2, 'bp') * env(t, .001, .018) * .2 + Math.sin(TAU * 120 * t) * env(t, .002, .03) * .1, .2, .6); }
const boom = (t0, a = 1, f0 = 62, d = .7) => put(t0, 4, t => Math.tanh(1.8 * Math.sin(TAU * (26 * t + (f0 - 26) * .12 * (1 - Math.exp(-t / .12)))) * env(t, .004, d)) * .55 * a, 0, .35);
const thud = (t0, a = 1, f0 = 200, pan = 0, rv = .5) => { const f = svf(), g = svf(); put(t0, .4, t => (f(rnd(), f0, 1.2) * env(t, .003, .04) * 2 + g(rnd(), 1700, 1.5, 'bp') * env(t, .002, .02) * .15) * a, pan, rv); };
T.stepTimes().forEach((t0, i) => thud(t0, .5 * (.8 + .4 * hash(i)), 210 + 60 * hash(i * 3), i % 2 ? .18 : -.18, .35));
// heart monitor: gets louder as we walk up to it
const near = t => .25 + .75 * ss(1, 9, t);
for (const b of T.beats) put(b, .14, t => (Math.sin(TAU * 960 * t) + .25 * Math.sin(TAU * 1920 * t)) * Math.min(1, t / .004) * (1 - ss(.085, .12, t)) * .10 * near(b), .3, .55);
for (const [a, b] of [[B.flat, B.pulse - .25], [B.empty, B.night]]) put(a, b - a, t => (Math.sin(TAU * 960 * t) + .25 * Math.sin(TAU * 1920 * t)) * ss(0, .01, t) * .075 * (1 - .45 * ss(.8, 3, t)), .3, .3);
// lamps
for (const t0 of [B.dark1, B.dark2, B.night - .05]) { boom(t0, .6, 90, .45); thud(t0, 1, 700, 0, .9); }
// sheet rustle: sitting up in the dark, sliding off the bed
for (const [t0, len, a] of [[13.7, 1.1, .5], [17.5, .6, .9], [B.up + .2, .5, .25]]) { const f = svf(); put(t0, len, t => f(rnd(), 2300 + 900 * Math.sin(t * 19), .8, 'bp') * Math.sin(Math.PI * t / len) ** 1.5 * (.5 + .5 * hash(Math.floor(t * 40))) * .16 * a, .15, .6); }
for (const t0 of [14.1, 14.6]) { const f = svf(); put(t0, .35, t => f((t * 74 % 1 < .12 ? 1 : 0), 900 + 700 * t, 9, 'bp') * .35 * env(t, .03, .15), .1, .8); } // bed frame creak
const stab = (t0, a, base = 233, len = 2.2) => { const ph = Array.from({ length: 9 }, (_, i) => [base * 2 ** ((i % 3) / 12 + Math.floor(i / 3)) * (1 + .006 * rnd()), 0]), f = svf(); put(t0, len, t => { let s = 0; for (const p of ph) { p[1] = (p[1] + p[0] * (1 + .006 * Math.sin(TAU * 6.5 * t + p[0])) / SR) % 1; s += p[1] * 2 - 1; } return f(s, 900 + 3800 * Math.exp(-t / .3), .9) * env(t, .006, len * .3) * .045 * a; }, 0, .7); };
boom(B.sit, 1, 80, .9); stab(B.sit, 1, 220, 2); stab(B.empty, .4, 185, 1.6);
// bare feet run past behind the camera, left to right: this is why the operator turns round
for (let k = 0; k < 9; k++) thud(22.6 + k * .155, .35 + .07 * k, 330, mix(-.9, .9, k / 8), .9);
stab(B.behind[1], .9, 247, 1.6); boom(B.behind[1], .9); boom(B.behind[2], .4);
for (let k = 0; k < 6; k++) thud(30.25 + k * .13, .55 - .07 * k, 330, mix(.1, -.3, k / 5), 1); // and is gone, upwards
for (const t0 of [32.3, 33.4, 34.2, 34.75]) put(t0, .5, t => Math.sin(TAU * (700 * t + 900 * t * t)) * env(t, .002, .035) * .09, -.1, 1); // drip from above
// breathing of the operator; he holds his breath before each reveal
for (let t0 = 1.6; t0 < B.end - .4;) { if ([[11.7, 15.3], [34.9, 39.2], [41, 42.6]].some(([a, b]) => t0 > a && t0 < b)) { t0 += .3; continue; } const fear = ss(8, 32, t0), P = mix(3.4, .95, fear);
  for (const [o, len, f, a] of [[0, P * .36, 1500, .8], [P * .45, P * .42, 950, 1]]) { const fl = svf(), f2 = svf(); put(t0 + o, len, t => { const e = Math.sin(Math.PI * t / len) ** 1.6, n = rnd(); return (fl(n, f * (1 + .2 * e), 2.2, 'bp') * .07 + f2(n, f * 2.1, 3, 'bp') * .03) * e * a * (.5 + fear); }, 0, .06); } t0 += P; }
// heartbeat of the operator
for (let t0 = B.sit + 1; t0 < B.lunge;) { const k = ss(B.sit, B.lunge, t0), a = .16 + .42 * k; for (const [o, v] of [[0, 1], [.17, .7]]) put(t0 + o, .3, t => Math.sin(TAU * (48 * t + 1.6 * (1 - Math.exp(-t / .03)))) * env(t, .006, .07) * a * v, 0, .05); t0 += mix(.95, .5, k); }
// the patient's wet rattle, above us, before we look up
for (const [t0, len, a] of [[32.9, 1.1, .35], [35.3, 1.5, .7], [37.4, 1.7, 1.2]]) { const f = svf(), g = svf(); put(t0, len, t => { const p = (t * (31 - 7 * t)) % 1 < .18 ? 1 : 0; return (f(p * (1 + .5 * rnd()), 720, 5, 'bp') + g(p * (1 + .5 * rnd()), 1850, 6, 'bp') * .6) * Math.sin(Math.PI * t / len) * .5 * a; }, .05, .7); }
{ const f = svf(); for (const t0 of [37.35, 37.8, 38.2, 38.5, 41.1, 42.0, 42.45]) for (let k = 0; k < 5; k++) put(t0 + k * (.045 + .03 * hash(k + t0)), .05, t => f(rnd(), 1700, 5, 'bp') * env(t, .0006, .006) * .9, .1, .5); }
// cluster drone: none until nightshot, drops out at the look up, returns under the stare
{ const P = [41.2, 43.7, 61.7, 65.4, 87.3, 92.5, 130.8, 138.6].map(f => [f, 0]), f = svf(); put(B.night, B.end - B.night, t => { const q = t + B.night, a = .045 * ss(B.night, 30, q) * (1 - ss(30.5, 31.5, q)) + .17 * ss(36, 39.1, q) * (1 - ss(40, 41, q)) + .14 * ss(42, B.end, q), up = 1 + .6 * ss(36.4, 39.2, q) + .4 * ss(42.3, B.end, q); let s = 0; for (const p of P) { p[1] = (p[1] + p[0] * up / SR) % 1; s += p[1] * 2 - 1; } return f(s, 240 + 1500 * ss(36, 39.2, q), 1.1) * a * .6; }, 0, .3); }
// tape damage follows the picture
{ const f = svf(), g2 = svf(); let g = 0, tear = 0; put(0, B.end, (_, i) => { const t = i / SR; if (i % 240 === 0) { g = glitch(t); tear = hash(i / 240) > .5 ? 1 : .35; } if (g < .01) return 0; return (f(rnd(), 1900, .6, 'bp') * .30 + g2(rnd(), 5200, .8, 'bp') * .12 + .05 * Math.sign(Math.sin(TAU * 59.94 * t))) * g * g * tear; }, 0, .12); }
// two screams: the drop, then the crawl into the lens
const scream = (t0, len, f0, a, atk) => { const V = [1, 1.013, 1.498, 2.04].map(m => [m, 0]), F = [svf(), svf(), svf()]; put(t0, len, t => { const k = t / len, f = f0 + 480 * k + 40 * Math.sin(TAU * 27 * t) + 60 * T.vnoise(t * 50); let s = 0; for (const v of V) { v[1] = (v[1] + f * v[0] / SR) % 1; s += v[1] * 2 - 1; } s += rnd() * 1.6; return Math.tanh((F[0](s, 950, 5, 'bp') + F[1](s, 2500, 6, 'bp') * .9 + F[2](s, 3900, 6, 'bp') * .6) * 1.1) * a * ss(0, atk, t) * (1 - ss(len - .04, len, t)); }, 0, .3); };
boom(B.lunge, 1.2, 95, 1); stab(B.lunge, 1.5, 277, 1.6); scream(B.lunge + .06, B.fall - B.lunge + .1, 420, .42, .12);
thud(B.fall + .3, 2.2, 260, 0, .4); thud(B.fall + .52, 1.1, 320, .1, .4); boom(B.fall + .3, .8); // camera hits the floor
for (const t0 of B.feet) { thud(t0, 1.1, 240, 0, .7); boom(t0, .5); }
for (let k = 0; k < 7; k++) thud(B.crawl + k * .1, .8 + .1 * k, 300, k % 2 ? .5 : -.5, .4); scream(B.crawl + .2, B.end - B.crawl - .2, 380, .44, .5);
for (const [t0, a] of [[.12, 1], [.3, .6], [B.end + .02, 1.1], [B.end + .2, .6]]) { const f = svf(); put(t0, .2, t => (f(rnd(), 900, 1.4, 'bp') * .5 + Math.sin(TAU * 95 * t) * .5) * env(t, .001, .022) * a, 0, 0); }
finish(B.end, process.argv[2]);
