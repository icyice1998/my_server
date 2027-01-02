// node music-old-axe.mjs out/music.wav - score and effects for "Just an Old Axe"
import { studio, hash, ss, TAU, hz } from './synth.mjs';
const s = studio(40), { piano, strings, drum, cym, swell, box, thud, whoosh, flap, growl, heart, glass, bed } = s;
const C = { Am: [33, 57, 60, 64, 69], F: [29, 53, 57, 60, 69], Dm: [38, 50, 57, 62, 65], E: [28, 52, 56, 59, 64], C: [36, 48, 55, 60, 64], G: [31, 50, 55, 59, 67] };
const calm = (t0, len, n, v = .36, str = 0) => { const [b, ...c] = C[n], F = [0, 1, 2, 3, 2, 1]; piano(t0, b + 12, v * 1.15, len); for (let i = 0; i * .42 < len - .1; i++) piano(t0 + i * .42, c[F[i % 6]], v * (i % 3 ? .8 : 1), 1.8); if (str) strings(t0, len, [b + 12, ...c], str, 1100, .5); };
const hot = (t0, len, n, v = 1) => { const [b, ...c] = C[n], st = .2; strings(t0, len, [b + 12, ...c], v, 2100, .12); piano(t0, b + 12, .6, len); for (let i = 0; i * st < len - .05; i++) { if (i % 4 === 0 || i % 8 === 3 || i % 8 === 6) drum(t0 + i * st, (i % 4 ? .6 : 1) * v); strings(t0 + i * st, .1, [c[i % 4]], .7 * v, 2600, .01); } };
const tune = (t0, beat, notes, play) => { let t = t0; for (const [m, d] of notes) { if (m) play(t, m, d * beat); t += d * beat; } }, lead = v => (t, m, d) => { strings(t, d, [m, m + .04], v, 3200, .09); piano(t, m, .5, d + .8); };
// score
calm(.2, 2.4, 'Am'); calm(2.6, 2.4, 'F', .34, .3); swell(6.6, 1.5, 1);
hot(6.6, 2.4, 'Am'); hot(9, 1.9, 'F'); hot(10.9, 1.7, 'Dm', 1.1); hot(12.6, 2.4, 'E', 1.1);
calm(15, 3.2, 'F', .34, .7); tune(15.3, .6, [[72, 1], [76, 1], [79, 2], [77, .8]], box);
hot(18.2, 1.35, 'Am', 1.1); strings(19.55, .8, [45, 52, 57, 60, 64], 1.3, 1500, .05); hot(20.4, 1.2, 'G', 1.1);
strings(21.6, 3, [41, 48, 53, 57, 60, 69], 1.25, 2200, .2); tune(21.6, .5, [[81, 2], [79, 1], [76, 3]], lead(1.5));
strings(26.8, 3, [45, 52, 57, 60], .7, 700, 1); [[27, 69], [27.9, 67], [28.8, 64]].forEach(([t, m]) => piano(t, m, .36, 2));
calm(30, 3.4, 'Am', .32, .25); calm(33.4, 2.6, 'F', .38, .6); tune(34.5, .5, [[72, 1], [76, 1], [79, 1]], box);
calm(36, 1.3, 'G', .42, .8); strings(37.3, 2.4, [36, 48, 55, 60, 64, 72], 1.1, 1800, .4); piano(37.3, 36, .6, 2.6); tune(37.3, .45, [[76, 1], [79, 1], [84, 3]], lead(1.3));
// effects
for (let t = .15; t < 1.4; t += .42) thud(t, .15, 260); thud(3.3, .2, 400); whoosh(5.1, .5, .5);
const roar = (a, b, v) => bed(a, b, t => 480 + 200 * Math.sin(t * 7), v, 'lp', .8, t => 1 + .4 * Math.sin(t * 13) * Math.sin(t * 5.3)), crackle = (a, b) => { for (let i = 0, t = a; t < b; i++, t += .04 + .16 * hash(i + a)) thud(t, .05 + .1 * hash(i * 3), 900); };
roar(6.4, 15, .26); roar(15, 18.2, .14); roar(18.2, 24.6, .28); roar(24.6, 29.8, .1); crackle(6.6, 24.6); crackle(25, 29.5);
s.put(6.6, 2.6, t => Math.sin(TAU * (760 * t - 130 / (TAU * .55) * Math.cos(TAU * .55 * t))) * .035 * ss(0, .3, t) * (1 - ss(2, 2.6, t)), -.4, .6); // siren
for (let t = 6.7; t < 9; t += .21) thud(t, .22, 260); whoosh(11.35, .4, 1.2); thud(11.75, 2, 150); drum(11.75, 1.5); cym(11.75, .7); flap(11.8, 24, .7, .8);
for (let t = 12.65; t < 13.6; t += .19) thud(t, .25, 240); whoosh(13.55, .7, 1.1); growl(13.3, .8, .6, 40); thud(14.1, 1.7, 110); flap(14.1, 16, .7, .6);
for (let t = 18.25; t < 19.4; t += .19) thud(t, .25, 240); whoosh(19.1, .45, 1.2); thud(19.55, 2.2, 130); cym(19.55, 1.6); drum(19.55, 1.6); [19.7, 20.1].forEach(t => heart(t, .8)); growl(20, .9, .5, 38); thud(20.9, 1.2, 110);
swell(21.6, .5, 1); glass(21.6, 1.6); thud(21.6, 1.5, 300); cym(21.6, 1.4); whoosh(21.7, 2.4, .5); thud(24.5, 1.4, 120);
thud(24.72, 2.3, 90); drum(24.72, 2, 110); drum(24.95, 1.6, 90); growl(24.7, 1.9, 1.3, 32); bed(24.7, 26.9, t => 1500 * Math.exp(-t * 1.6) + 90, .9); flap(25, 30, 1.6, .7);
for (let t = 33.5; t < 34.4; t += .42) thud(t, .14, 320); flap(37.5, 4, .4, .2);
s.finish(process.argv[2], t => 1 - .65 * ss(24.45, 24.6, t) * (1 - ss(24.66, 24.72, t)));
