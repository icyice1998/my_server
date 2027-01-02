// node music-cut-rope.mjs out/music.wav - score and effects for "Who Cut the Rope?"
import { studio, hash, ss } from './synth.mjs';
const s = studio(44), { piano, strings, drum, cym, swell, box, thud, whoosh, flap, growl, heart, bed } = s;
const C = { Dm: [38, 50, 57, 62, 65], Bb: [34, 50, 53, 58, 65], F: [29, 53, 57, 60, 65], C: [36, 48, 55, 60, 64], Gm: [31, 50, 55, 58, 62], A: [33, 49, 52, 57, 64] };
const calm = (t0, len, n, v = .36, str = 0) => { const [b, ...c] = C[n], F = [0, 2, 1, 3, 2, 1]; piano(t0, b + 12, v * 1.15, len); for (let i = 0; i * .45 < len - .1; i++) piano(t0 + i * .45, c[F[i % 6]] + 12, v * (i % 3 ? .75 : 1), 2); if (str) strings(t0, len, [b + 12, ...c], str, 1000, .6); };
const hot = (t0, len, n, v = 1) => { const [b, ...c] = C[n], st = .22; strings(t0, len, [b + 12, ...c], v, 1900, .15); for (let i = 0; i * st < len - .05; i++) { if (i % 4 === 0 || i % 8 === 3) drum(t0 + i * st, (i % 4 ? .6 : 1) * v); strings(t0 + i * st, .1, [c[i % 4] + 12], .6 * v, 2400, .01); } };
const tune = (t0, beat, notes, play) => { let t = t0; for (const [m, d] of notes) { if (m) play(t, m, d * beat); t += d * beat; } }, lead = v => (t, m, d) => { strings(t, d, [m, m + .04], v, 3000, .1); piano(t, m, .48, d + .8); };
// score
calm(.2, 2, 'Dm', .32); calm(2.2, 2.8, 'Bb', .32, .25); swell(6, 1, 1.1); strings(6, 1.5, [38, 45, 50, 53, 57], 1.1, 1500, .05);
calm(7.7, 1.8, 'F', .36, .4); calm(9.5, 1.7, 'C', .36, .4); hot(11.2, 2.6, 'Dm', .75); hot(13.8, .95, 'Gm', 1); strings(14.75, 1.8, [41, 48, 53, 57, 65], 1.15, 1900, .05); tune(14.95, .4, [[77, 1], [76, 1], [72, 2]], lead(1.1));
calm(16.7, 2.1, 'Bb', .32, .45); calm(18.8, 2, 'F', .34, .5); tune(18.9, .5, [[69, 1], [72, 1], [77, 1.6]], box);
hot(21, .8, 'Dm', 1); hot(21.8, 1.8, 'A', 1.15); strings(23.6, 1.5, [46, 53, 58, 62, 65], .8, 900, .4); piano(23.9, 77, .36, 2); piano(24.5, 74, .32, 2);
strings(25.1, 1.2, [57, 64, 73], .6, 1500, .5); strings(26.7, 2.3, [38, 50, 57, 62], .7, 700, .6); [[27, 69], [27.7, 65], [28.4, 62]].forEach(([t, m]) => piano(t, m, .34, 2));
calm(30.3, 2, 'Bb', .3, .5); calm(32.3, 1.7, 'C', .36, .8); tune(32.5, .4, [[69, 1], [72, 1], [77, 2]], box);
piano(34.2, 50, .4, 2); strings(34.2, 1.3, [50, 57, 62], .35, 800, .5);
calm(36.6, 2.4, 'Bb', .36, .5); calm(39, 1.6, 'C', .42, .9); tune(39, .4, [[69, 1], [72, 1], [77, 1], [79, 1]], lead(1.2));
strings(40.6, 2.8, [41, 48, 53, 57, 60, 65], 1.05, 1800, .3); piano(40.6, 41, .6, 3); tune(40.6, .45, [[81, 1.5], [79, .5], [77, 1], [72, 1], [77, 2]], lead(1.1));
// effects
const wind = (a, b, v) => { bed(a, b, t => 620 + 260 * Math.sin(t * 1.3 + a) + 120 * Math.sin(t * 3.1), v, 'bp', 2.2); bed(a, b, 260, v * .6); };
wind(5.2, 7.7, .3); wind(7.6, 11.2, .07); wind(11.2, 13.8, .15); wind(13.8, 16.6, .32); wind(16.6, 21, .05); wind(21, 26.6, .3); wind(26.6, 29.4, .2); wind(29.4, 34, .06); wind(36.6, 40.5, .04);
whoosh(6, 1.5, 1); for (let t = 11.3; t < 13.8; t += .33) { thud(t, .5, 520); flap(t + .02, 3, .15, .25); }
growl(13.8, 1, .8, 34); flap(13.9, 24, 2.2, .7); whoosh(14.2, .5, 1); thud(14.75, 1.5, 200); cym(14.75, .5);
flap(21.1, 10, .6, .6); thud(21.8, 2.1, 110); drum(21.8, 1.5); growl(21.8, 1.6, 1, 34); flap(21.85, 30, 1.3, .9); thud(22.05, 1.1, 300);
[23.8, 24.5, 25.1, 25.6, 26.05].forEach((t, i) => heart(t, .5 + .1 * i)); for (let i = 0; i < 8; i++) whoosh(25.3 + i * .15, .13, .5); thud(26.58, 1.6, 420); cym(26.58, .5); whoosh(26.7, 1.8, .6);
for (let t = 30.7; t < 32.2; t += .5) thud(t, .22, 200); flap(32.3, 4, .3, .2); [35.55, 35.75, 35.95].forEach(t => thud(t, 1, 210));
thud(36.65, .4, 160); flap(39.1, 5, .4, .25); flap(41, 6, .8, .2); thud(41.95, .3, 300);
for (let t = 16.8; t < 20.8; t += .11 + .2 * hash(t)) thud(t, .02 + .03 * hash(t * 3), 900);
s.finish(process.argv[2], t => 1 - .8 * ss(26.3, 26.45, t) * (1 - ss(26.55, 26.58, t)));
