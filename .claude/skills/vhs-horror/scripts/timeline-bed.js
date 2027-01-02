// Story 2, "The bed": a covered patient flatlines, sits up, vanishes, and is found on the ceiling.
import { ss, mix, clamp, hash, vnoise, lerpKeys, makeWalk } from './timeline.js';
export { FPS, DUR, ss, mix, clamp, hash, vnoise, lerpKeys } from './timeline.js';
export const STORY = 'bed';
export const TEXT = { date: '2003.08.13', clock: [3, 12, 40], signBig: 'ICU 2', signSmall: 'หออภิบาลผู้ป่วยหนัก',
  doors: ['501', '502', '503', '504', '505', '506', '507', '508'] };
export const B = { start: .9,
  flat: 9.6,      // monitor flatlines
  dark1: 12.0,    // lamps out; the heartbeat comes back in the dark
  pulse: 13.3,
  sit: 15.0,      // lamps on: the body is sitting up under the sheet
  dark2: 17.4, empty: 18.2,   // lamps on: bed empty, sheet on the floor
  night: 20.8,    // NIGHTSHOT
  turn: 24.0,     // operator spins round
  behind: [26.4, 28.3, 30.0], // far behind, close behind, gone
  back: 31.0,     // turns back to the bed
  up: 35.0,       // looks up
  lunge: 39.2,    // it drops
  fall: 39.95,    // camera hits the floor
  feet: [41.0, 41.9], crawl: 42.8, end: 44.0 };
const W = makeWalk([[0,0],[.9,.95],[8.4,1],[9.5,0],[15.9,0],[16.1,-.75],[16.8,-.5],[17,0],[32.6,0],[33,.22],[34.4,.22],[34.8,0],[45,0]]);
export const walk = W.walk, stepPhase = W.stepPhase, stepTimes = W.stepTimes;

const HITS = [[B.start, .9, .5], [B.night, 1, .5], [B.behind[0], .55, .25], [B.behind[1], .8, .35], [B.behind[2], .9, .35], [B.fall, 1, .32], [B.feet[0], .6, .2], [B.feet[1], .8, .25]];
export const glitch = t => { if (t >= B.end) return .6 * (1 - ss(B.end, B.end + .2, t));
  let g = 0; for (const [c, a, w] of HITS) g = Math.max(g, a * (1 - ss(0, w, Math.abs(t - c))));
  return Math.max(g, t > B.lunge ? .16 : 0, t > B.crawl ? .22 : 0, ss(B.end - .15, B.end, t)); };
export const power = t => { const f = Math.floor(t * 30), h = hash((f >> 1) + 50);
  if (t < B.dark1 - .8) return h > .94 ? .5 : 1;
  if (t < B.dark1) return h > .5 ? 1.1 : .15;
  if (t < B.sit) return 0;
  if (t < B.sit + .25) return h > .5 ? 1.2 : 0;
  if (t < B.dark2) return h > .9 ? .6 : 1;
  if (t < B.empty) return 0;
  if (t < B.night) return t > B.night - .5 ? (h > .5 ? 1 : .1) : 1;
  if (t < B.fall) return 0;
  return h > .78 ? .15 : .85; };
export const isNight = t => t >= B.night && t < B.fall;
export const isBlue = t => t < B.start - .05 || t >= B.end;

// heart monitor: beat times and trace
export const beats = []; for (let t = 1.1; t < B.flat; t += .96) beats.push(t); for (let t = B.pulse; t < B.dark2; t += mix(.85, .36, ss(B.pulse, 16.6, t))) beats.push(t);
export const screenOn = t => t < B.night + .1;
export const flatline = t => (t > B.flat && t < B.pulse) || (t > B.empty && t < B.night);
export const ecg = t => { let y = .02 * vnoise(t * 9); for (const b of beats) { const d = t - b; if (d > -.2 && d < .5) y += .1 * Math.exp(-(((d + .13) / .03) ** 2)) + Math.exp(-((d / .012) ** 2)) - .3 * Math.exp(-(((d - .03) / .012) ** 2)) + .2 * Math.exp(-(((d - .26) / .05) ** 2)); } return y; };
export const bedState = t => t < B.dark1 + 1 ? 'lying' : t < B.dark2 + .3 ? 'sitting' : 'empty';
export const afTimes = [[9.3, .4], [15.2, .4], [18.4, .4], [B.night + .25, .5], [24.5, .4], [28.5, .3], [31.7, .4], [36.9, .35], [40.5, .4]];

// what the camera operator and the patient do at time t
export const direct = t => {
  const cz = -walk(t), T = Math.PI, key = K => { for (let i = 1; i < K.length; i++) if (t < K[i][0]) return mix(K[i-1][1], K[i][1], ss(K[i-1][0], K[i][0], t)); return K[K.length-1][1]; };
  const o = { zoom: key([[0,1],[10,1],[11.6,1.3],[14.9,1.3],[15.9,1.45],[16.1,1],[36.6,1],[38.8,1.3],[39.2,1.3],[39.4,1]]), y: 1.56, roll: 0, lock: 0, fig: null };
  o.yaw = key([[0,.1],[2.2,.14],[3.4,0],[18.8,-.12],[19.6,-.12],[20.1,.45],[20.6,-.45],[21.2,-.5],[22,-.5],[22.6,.35],[23.2,.3],[24,0],[24.55,T],[31,T],[31.6,2*T],[45,2*T]]) * -1;
  o.pitch = key([[0,-.03],[7,-.04],[9.5,-.15],[17.3,-.13],[18.4,-.13],[18.8,-.40],[19.6,-.38],[20.2,-.08],[31,-.05],[31.7,-.42],[35,-.46],[36.7,.33],[39.9,.36],[40.3,.03],[45,.03]]);
  o.exp = isNight(t) ? 2.3 : power(t) < .01 ? mix(2.2, 3.3, ss(0, 1, t - (t < B.sit ? B.dark1 : B.dark2))) : t > B.fall ? 2.5 : t > B.sit ? mix(3.4, 2.3, ss(0, .5, (t - (t > B.empty ? B.empty : B.sit)))) : 2.3;
  o.torch = isNight(t) ? mix(1, .42, ss(B.lunge + .2, B.lunge + .5, t)) : t > B.fall ? .5 : .28;
  if (t >= B.fall) { const k = ss(B.fall, B.fall + .32, t); o.y = mix(1.5, .15, k) + .06 * Math.abs(Math.sin((t - B.fall) * 14)) * Math.exp(-(t - B.fall) * 5); o.roll = mix(0, 1.12, k); }
  const stand = (z, ry, x = .08) => ({ x, y: 0, z, rx: 0, ry, flip: 0, neck: [.1, 0, -.35], out: .03, fwd: 0, el: -.12, mouth: .2, hang: 0, stand: 1 });
  if (t >= B.behind[0] && t < B.behind[1]) o.fig = stand(cz + 9, T, -.1);
  else if (t >= B.behind[1] && t < B.behind[2]) o.fig = stand(cz + 3.6, T, .05);
  else if (t >= 34 && t < B.fall) { // on the ceiling, head bent back, looking at us upside down
    const k = clamp((t - B.lunge) / .5), e = k * k * (1.5 - .5 * k), tw = ss(37.3, 38.6, t), hz = cz - 2.05, j = t > 37.3 && t < B.lunge ? (hash(Math.floor(t * 12)) > .7 ? .1 * (hash(Math.floor(t * 24)) - .5) : 0) : 0;
    o.fig = { x: mix(.08, 0, e), y: mix(2.50, 1.66, e), z: mix(hz, cz - .36, e) - 1.78, rx: T / 2, ry: 0, flip: 1, neck: [mix(-1.5, -1.95, ss(36, 36.9, t)) + .42 * e, j, mix(0, .45, tw) * (1 - e) + j], out: mix(1.75, 2.35, e), fwd: -.15, el: -.35, mouth: mix(.1, 1.1, Math.max(ss(38, 39.1, t) * .5, e)), hang: 1, stand: 0 };
    o.lock = ss(B.lunge + .05, B.lunge + .4, t); }
  else if (t >= B.feet[0] && t < B.feet[1]) o.fig = stand(cz - 2.5, 0, .12);
  else if (t >= B.feet[1] && t < B.crawl - .12) o.fig = stand(cz - 1.25, 0, .1);
  else if (t >= B.crawl - .12 && t < B.end) { const k = clamp((t - B.crawl) / .75), e = k * k * (3 - 2 * k), s = Math.sin(t * 22) * (1 - k);
    o.fig = { x: .04 * s, y: .24, z: mix(cz - 2.1, cz - .56, e) - 1.78, rx: T / 2, ry: .1 * s, flip: 0, neck: [-1.45, 0, .5 - .9 * e], out: .35, fwd: -2.3 + .35 * s, el: -.5, mouth: .5 + .8 * e, hang: .8, stand: 0 };
    o.lock = e; }
  return o; };
