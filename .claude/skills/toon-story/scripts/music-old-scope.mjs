// node music-old-scope.mjs out/music.wav - score and effects for "Just an Old Scope"
import { studio, hash, ss, TAU, hz } from './synth.mjs';
const s = studio(43), { put, svf, rnd, piano, strings, drum, cym, swell, box, thud, whoosh, flap, growl, heart, glass, bed } = s;
const C = { Dm: [38, 50, 57, 62, 65], Bb: [34, 50, 53, 58, 65], Gm: [31, 50, 55, 58, 62], A: [33, 49, 52, 57, 64], F: [29, 53, 57, 60, 65], C: [36, 48, 55, 60, 64] };
const calm = (t0, len, n, v = .36, str = 0) => { const [b, ...c] = C[n], F = [0, 1, 2, 3, 2, 1]; piano(t0, b + 12, v * 1.15, len); for (let i = 0; i * .42 < len - .1; i++) piano(t0 + i * .42, c[F[i % 6]], v * (i % 3 ? .8 : 1), 1.8); if (str) strings(t0, len, [b + 12, ...c], str, 1100, .5); };
const hot = (t0, len, n, v = 1) => { const [b, ...c] = C[n], st = .2; strings(t0, len, [b + 12, ...c], v, 2100, .12); piano(t0, b + 12, .6, len); for (let i = 0; i * st < len - .05; i++) { if (i % 4 === 0 || i % 8 === 3 || i % 8 === 6) drum(t0 + i * st, (i % 4 ? .6 : 1) * v); strings(t0 + i * st, .1, [c[i % 4]], .7 * v, 2600, .01); } };
const hush = (t0, len, notes, v = .7) => { strings(t0, len, notes, v, 800, .4); for (let t = t0 + .1; t < t0 + len - .2; t += .5) put(t, .05, q => Math.sin(TAU * 1900 * q) * Math.exp(-q * 110) * .1, .3, .3); }; // held breath: low strings and a ticking clock
const tune = (t0, beat, notes, play) => { let t = t0; for (const [m, d] of notes) { if (m) play(t, m, d * beat); t += d * beat; } }, lead = v => (t, m, d) => { strings(t, d, [m, m + .04], v, 3200, .09); piano(t, m, .5, d + .8); };
const shot = (t, v = 1) => { const f = svf(), g = svf(); put(t, .5, q => (f(rnd(), 6800, .7, 'hp') * Math.exp(-q * 60) * .9 + g(rnd(), 1400 * Math.exp(-q * 9) + 160) * Math.exp(-q * 9) * 1.5) * v, 0, .8); thud(t, 1.7 * v, 160); [.34, .62, .95].forEach((d, i) => { const e = svf(); put(t + d, .5, q => e(rnd(), 700 - 160 * i) * Math.exp(-q * 9) * .22 * v * .6 ** i, i % 2 ? .6 : -.6, .7); }); }, ping = t => put(t, .5, q => Math.sin(TAU * (2600 * q - 900 * q * q)) * Math.exp(-q * 9) * .09, .5, .6), bolt = t => { thud(t, .35, 900); thud(t + .11, .45, 700); };
// score
calm(.05, 2.4, 'Dm'); calm(2.5, 2.3, 'Bb', .34, .3); swell(6.4, 1.3, 1);
hot(6.4, 2.4, 'Dm'); hush(8.8, 1.05, [38, 45, 50]); hot(9.95, 1.2, 'Gm', .8); hush(11.2, 2.4, [38, 45, 50, 57], .8); hush(13.6, 1.5, [33, 45, 52, 57, 61], 1.1); swell(15.1, 1.1, .9);
strings(15.5, 1.1, [57, 64, 69, 76], .9, 2600, .1); strings(17.7, 2.5, [46, 53, 58], .6, 700, .9); tune(18.2, .5, [[69, 1], [70, 1], [65, 2]], box);
strings(20.2, 2.7, [38, 50, 57, 62], .85, 1000, .5); hot(22.9, 2.6, 'A', 1.1); hush(25.5, 1.95, [33, 45, 52, 57], 1); hot(28.1, .6, 'Dm', 1.2);
strings(30.4, 2.7, [41, 48, 53, 57, 60, 65], 1, 1700, .9); tune(30.9, .5, [[77, 1.5], [76, .5], [72, 2]], lead(1.2));
calm(33.3, 2.8, 'Dm', .32, .25); calm(36.2, 1.3, 'Bb', .36, .5); calm(37.5, 1.7, 'C', .4, .7); strings(39.2, 3.4, [41, 48, 53, 57, 60, 65], 1.1, 1800, .4); piano(39.2, 41, .6, 3); tune(39.5, .45, [[72, 1], [77, 1], [81, 1.5], [79, .5], [77, 3]], lead(1.2));
// effects
for (let t = .1; t < 1.3; t += .42) thud(t, .15, 260); thud(3.2, .2, 500); whoosh(4.9, .5, .5); bed(6.3, 33, t => 300 + 90 * Math.sin(t * .9), .09);
for (let t = 6.45; t < 7.95; t += .19) thud(t, .22, 260); [6.65, 6.97, 7.29, 7.61].forEach((t, i) => { shot(t, .55); ping(t + .03); flap(t + .04, 4, .2, .3); }); whoosh(7.7, .3, .8);
whoosh(9.1, .35, .4); shot(9.85, 1); put(9.87, .9, q => (Math.sin(TAU * 1150 * q) + .5 * Math.sin(TAU * 2730 * q)) * Math.exp(-q * 6) * .16, .2, .6); whoosh(9.95, .7, .6);
[11.4, 12.2, 13].forEach(t => heart(t, .6)); put(12.35, .8, q => Math.sin(TAU * hz(96) * q) * Math.exp(-q * 5) * .07, .3, .8); bolt(13.75); bolt(14.2); [13.65, 14.3, 14.8].forEach(t => heart(t, .9));
shot(15.15, 1.1); shot(15.2, .9); whoosh(15.55, 1, .9); ping(16.05); thud(16.65, 2, 150); glass(16.65, 1.6); cym(16.65, 1); thud(17.15, 1, 120); flap(17.5, 8, .6, .3);
[20.3, 20.95, 21.6, 22.2, 22.65].forEach(t => heart(t, .8)); for (let t = 20.4; t < 22.8; t += .39) thud(t, .14, 300);
growl(22.9, 2.6, 1.2, 32); flap(23.1, 34, 2.4, .7); for (let t = 23.2; t < 25.4; t += .36) { thud(t, .45, 700); put(t, .2, q => Math.sin(TAU * 1700 * q) * Math.exp(-q * 30) * .08, .3, .2); }
[25.7, 26.3, 26.85].forEach(t => heart(t, 1)); shot(27.5, 1.3); put(27.52, .9, q => (Math.sin(TAU * 1480 * q) + .6 * Math.sin(TAU * 3310 * q)) * Math.exp(-q * 7) * .2, 0, .6); flap(27.55, 14, .5, .6);
whoosh(28.1, .5, 1.2); thud(28.7, 2.3, 90); drum(28.7, 2, 100); drum(28.95, 1.4, 90); bed(28.7, 30.8, t => 1300 * Math.exp(-t * 1.5) + 90, .9); flap(28.8, 34, 1.7, .8); growl(28.7, 1.5, 1, 30);
for (let t = 36.25; t < 37.2; t += .42) thud(t, .13, 320); put(37.6, .5, q => Math.sin(TAU * 1900 * q) * Math.exp(-q * 9) * .05, .2, .5); flap(39.7, 4, .4, .2);
s.finish(process.argv[2], t => 1 - .7 * ss(27.25, 27.4, t) * (1 - ss(27.46, 27.5, t)));
