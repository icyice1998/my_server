// Sound toolbox shared by every story.
import fs from 'fs'; import * as T from './timeline.js';
const { DUR } = T; export const SR = 48000; const N = SR * DUR; export const TAU = 2 * Math.PI;
const L = new Float32Array(N), R = new Float32Array(N), send = new Float32Array(N);
let seed = 7; export const rnd = () => (seed = (seed * 16807) % 2147483647) / 1073741823.5 - 1;
// add a generator g(t since start, sample) at time t0; pan -1..1; rv = reverb send
export const put = (t0, len, g, pan = 0, rv = .3) => { const a = Math.round(t0 * SR), l = Math.cos((pan + 1) * Math.PI / 4) * 1.41, r = Math.sin((pan + 1) * Math.PI / 4) * 1.41;
  for (let i = 0; i < len * SR; i++) { const k = a + i; if (k < 0 || k >= N) continue; const v = g(i / SR, i); L[k] += v * l; R[k] += v * r; send[k] += v * rv; } };
export const svf = () => { let lo = 0, bd = 0; return (x, f, q = .7, m = 'lp') => { const F = 2 * Math.sin(Math.PI * Math.min(f, 7500) / SR); let hi; for (let k = 0; k < 2; k++) { hi = x - lo - bd / q; bd += F * hi * .5; lo += F * bd * .5; } return m === 'lp' ? lo : m === 'bp' ? bd : hi; }; };
export const env = (t, a, d) => t < a ? t / a : Math.exp(-(t - a) / d);


export function finish(end, file) {
// --- corridor reverb: 8-line feedback delay network, hard-cut when the tape stops ---
{ const D = [1687, 1999, 2311, 2741, 3167, 3623, 4127, 4691].map(n => new Float32Array(n)), lp = new Float32Array(8), x = new Float32Array(8);
  for (let i = 0; i < N; i++) { let sum = 0; for (let k = 0; k < 8; k++) { const d = D[k], v = d[i % d.length]; lp[k] += (v - lp[k]) * .42; x[k] = lp[k]; sum += lp[k]; } sum *= .25; const g = i / SR < end ? 1 : 0; for (let k = 0; k < 8; k++) D[k][i % D[k].length] = (x[k] - sum) * .87 + send[i] * .5; L[i] += g * (x[0] + x[2] + x[4] + x[6]) * .32; R[i] += g * (x[1] + x[3] + x[5] + x[7]) * .32; } }
// master: cheap-mic band limit, soft clip, normalise
const out = Buffer.alloc(44 + N * 4); let pk = 0; for (const c of [L, R]) { const f = svf(), h = svf(); for (let i = 0; i < N; i++) { c[i] = Math.tanh(f(h(c[i] * 1.35, 28, .7, 'hp'), 7400, .7)); pk = Math.max(pk, Math.abs(c[i])); } }
out.write('RIFF', 0); out.writeUInt32LE(36 + N * 4, 4); out.write('WAVEfmt ', 8); out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20); out.writeUInt16LE(2, 22); out.writeUInt32LE(SR, 24); out.writeUInt32LE(SR * 4, 28); out.writeUInt16LE(4, 32); out.writeUInt16LE(16, 34); out.write('data', 36); out.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { out.writeInt16LE(Math.round(L[i] / pk * 29000), 44 + i * 4); out.writeInt16LE(Math.round(R[i] / pk * 29000), 46 + i * 4); } fs.writeFileSync(file, out); console.log('peak before normalise', pk.toFixed(2));
}
