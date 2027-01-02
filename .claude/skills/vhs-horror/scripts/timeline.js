// Single source of truth for timing. Used by BOTH the picture (scene.js) and the sound (audio.mjs).
export const FPS = 30, DUR = 45;

// ---- EDIT ME: text and story beats (seconds) ----
export const TEXT = {
  date: '1999.11.23', clock: [2, 47, 13],           // on-screen clock at t=0
  signBig: 'WARD 4', signSmall: 'หอผู้ป่วยใน · INPATIENT',
  doors: ['401', '402', '403', '404', '405', '406', '407', '408'],
};
export const B = {
  start: 0.9,      // blue screen ends
  blackout: 8.2,   // ceiling lamps die
  bell: 11.2,      // nurse-call bell rings, camera pans to the door
  turn: 13.5,      // camera whips back: wheelchair now blocks the corridor
  night: 18.0,     // NIGHTSHOT on
  appear: 23.5,    // figure at the far end
  jump: [27.5, 30.3, 33.0],  // figure is closer after every glitch
  tilt: 34.5,      // head slowly tilts
  lights: 37.9,    // nightshot off, lamps on, it is RIGHT THERE
  lunge: 42.5,     // it runs
  end: 44.0,       // cut to blue
};
// ---- camera walking speed in m/s: [time, speed], linear in between ----
const SPEED = [[0,0],[.9,.9],[7.6,.95],[8.4,.15],[9.2,.75],[10.7,.75],[11.3,0],[13.9,0],[14.6,.12],[17.5,.12],
  [18,0],[19.2,.28],[26.8,.28],[27.5,0],[37.9,0],[38.35,0],[38.8,-2.3],[41.0,-2.1],[42.0,-.5],[42.4,0],[45,0]];
// --------------------------------------------------

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const mix = (a, b, k) => a + (b - a) * k;
export const lerpKeys = (K, t) => {
  if (t <= K[0][0]) return K[0][1];
  for (let i = 1; i < K.length; i++) if (t < K[i][0]) return mix(K[i-1][1], K[i][1], (t - K[i-1][0]) / (K[i][0] - K[i-1][0]));
  return K[K.length - 1][1];
};
export const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
export const vnoise = x => { const i = Math.floor(x), f = x - i; return mix(hash(i), hash(i + 1), f * f * (3 - 2 * f)) * 2 - 1; };

// integrate the walk once: position and footstep phase
export const makeWalk = S => {
const N = 240, pos = [0], ph = [0];
for (let i = 1; i <= DUR * N; i++) { const v = lerpKeys(S, i / N); pos[i] = pos[i-1] + v / N; ph[i] = ph[i-1] + Math.abs(v) / (Math.abs(v) > 1.4 ? .8 : .56) / N; }
const at = (a, t) => a[clamp(Math.round(t * N), 0, a.length - 1)];
const walk = t => at(pos, t), stepPhase = t => at(ph, t);
const stepTimes = () => { const o = []; for (let i = 1; i < ph.length; i++) if (Math.floor(ph[i]) > Math.floor(ph[i-1])) o.push(i / N); return o; };
return { walk, stepPhase, stepTimes }; };
export const { walk, stepPhase, stepTimes } = makeWalk(SPEED);

// tape damage 0..1
const HITS = [[B.start, .9, .5], [B.night, 1, .55], [B.jump[0], .7, .35], [B.jump[1], .75, .35], [B.jump[2], .9, .4], [B.lights, 1, .4], [41.3, .7, .25]];
export const glitch = t => {
  if (t >= B.end) return .6 * (1 - ss(B.end, B.end + .2, t));
  let g = 0; for (const [c, a, w] of HITS) g = Math.max(g, a * (1 - ss(0, w, Math.abs(t - c))));
  return Math.max(g, t > B.lunge ? Math.max(.28, .8 * (hash(Math.floor(t * 12)) > .72 ? 1 : 0), ss(B.end - .2, B.end, t)) : 0);
};
// mains power for the ceiling lamps, 0..1
export const power = t => {
  const f = Math.floor(t * 30);
  if (t < B.blackout - 1) return hash(f >> 1) > .93 ? .45 : 1;
  if (t < B.blackout) return hash(f >> 1) > .5 ? 1.15 : .15;
  if (t < B.lights) return 0;
  if (t > 39.9 && t < 40.15) return .05;
  if (t > 41.3 && t < 41.75) return .03;
  if (t > B.lunge - .35) return hash(f >> 1) > .45 ? 1.1 : .3;
  return 1;
};
export const isNight = t => t >= B.night && t < B.lights;
export const isBlue = t => t < B.start - .05 || t >= B.end;
// z position of the figure (null = absent). The camera looks toward -z.
export const figureZ = t => {
  const c = -walk(t);
  if (t < B.appear) return null;
  if (t < B.jump[0]) return c - 16;
  if (t < B.jump[1]) return c - 9;
  if (t < B.jump[2]) return c - 5;
  const near = -walk(B.jump[2]) - 2.75;
  if (t < B.lights) return near;
  const stand = near + .95;
  const k = clamp((t - B.lunge) / 1.05);
  return mix(stand, c - .60, k * k * (1.5 - .5 * k));
};
