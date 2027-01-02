import * as THREE from 'three';
import { VERT, FRAG, QUAD, BLUR, TONE, POST } from './shaders.js';
const q = new URLSearchParams(location.search), T = await import(q.get('story') === 'bed' ? './timeline-bed.js' : './timeline.js'), BED = T.STORY === 'bed';
const { B, TEXT, mix, ss, clamp, vnoise, hash } = T;

const W = +q.get('w') || 1920, H = +q.get('h') || 1080;
const portrait = H > W, K = Math.min(W, H) / 1080, SW = Math.round(W * .5), SH = Math.round(H * .5);
const R = new THREE.WebGLRenderer({ preserveDrawingBuffer: true }); R.setSize(W, H, false); document.body.append(R.domElement);
R.outputColorSpace = THREE.LinearSRGBColorSpace;
const rt = (w, h) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType });
const rtMain = rt(SW, SH), rtRefl = rt(SW >> 1, SH >> 1), rtA = rt(SW >> 2, SH >> 2), rtB = rt(SW >> 2, SH >> 2), rtTone = rt(SW, SH);

// ---------- uniforms shared by every surface ----------
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), arr = n => Array.from({ length: n }, () => v3());
const S = { uCam: { value: v3() }, uFwd: { value: v3() }, uRefl: { value: rtRefl.texture }, uRes: { value: new THREE.Vector2(SW, SH) },
  uLP: { value: arr(7) }, uLC: { value: arr(7) }, uTorch: { value: 0 }, uTC: { value: v3() }, uIR: { value: 0 },
  uFigZ: { value: 99 }, uFigX: { value: 0 }, uMirror: { value: 0 }, uMouth: { value: 0 }, uTilt: { value: 0 }, uHang: { value: 0 } };
const mat = (id, col = [1, 1, 1], o = {}) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide,
  uniforms: { ...S, uMat: { value: id }, uCol: { value: v3(...col) }, uEmit: { value: v3(...(o.emit || [0, 0, 0])) }, uMap: { value: o.map || null }, uFace: { value: o.face || 0 } } });
const scene = new THREE.Scene();
const add = (g, m, x = 0, y = 0, z = 0, p = scene) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); p.add(o); return o; };
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const rod = (a, b, r, m, p = scene, r2 = r) => { const A = v3(...a), C = v3(...b), d = C.clone().sub(A);
  const o = add(new THREE.CylinderGeometry(r2, r, d.length(), 10), m, 0, 0, 0, p); o.position.copy(A).addScaledVector(d, .5); o.quaternion.setFromUnitVectors(v3(0, 1, 0), d.normalize()); return o; };
const tex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t; };

// ---------- the ward corridor ----------
const X = 1.35, HT = 2.7, LEN = 38, END = -LEN + 4;
const plane = (w, h) => new THREE.PlaneGeometry(w, h);
const floor = add(plane(2 * X, LEN), mat(1), 0, 0, END + LEN / 2); floor.rotation.x = -Math.PI / 2;
add(plane(2 * X, LEN), mat(2), 0, HT, END + LEN / 2).rotation.x = Math.PI / 2;
for (const s of [-1, 1]) {
  add(plane(LEN, HT), mat(0), s * X, HT / 2, END + LEN / 2).rotation.y = -s * Math.PI / 2;
  add(box(.03, .12, LEN), mat(4, [.07, .09, .08]), s * (X - .015), .06, END + LEN / 2);          // skirting
  add(box(.05, .09, LEN), mat(4, [.24, .17, .10]), s * (X - .07), .92, END + LEN / 2);           // wooden handrail
}
add(plane(2 * X, HT), mat(0), 0, HT / 2, END);
const metal = mat(4, [.22, .24, .23]), dark = mat(4, [.05, .055, .05]);
rod([-.95, 2.56, 4], [-.95, 2.56, END], .05, metal); rod([-.8, 2.6, 4], [-.8, 2.6, END], .025, dark); rod([1.05, 2.58, 4], [1.05, 2.58, END], .035, metal);
for (let z = 2; z > END; z -= 2.4) { add(box(.34, .03, .05), dark, -.88, 2.52, z); }

const doorTex = (n, v) => tex(512, 1100, (c, w, h) => {
  c.fillStyle = '#4b5a4f'; c.fillRect(0, 0, w, h); c.fillStyle = '#3d4a41'; c.fillRect(0, h * .74, w, h * .26);
  c.fillStyle = '#05090a'; c.fillRect(150, 210, 212, 260); c.strokeStyle = '#7b8077'; c.lineWidth = 9; c.strokeRect(150, 210, 212, 260);
  c.strokeStyle = 'rgba(120,130,120,.35)'; c.lineWidth = 2; for (let i = 0; i < 12; i++) { c.beginPath(); c.moveTo(150 + i * 19, 210); c.lineTo(150 + i * 19, 470); c.moveTo(150, 210 + i * 23); c.lineTo(362, 210 + i * 23); c.stroke(); }
  c.fillStyle = '#9a9d92'; c.fillRect(430, 560, 24, 130); c.fillStyle = '#e4e2c2'; c.fillRect(166, 70, 180, 96); c.fillStyle = '#161a16'; c.font = 'bold 78px Liberation Mono, monospace'; c.textAlign = 'center'; c.fillText(n, 256, 145);
  c.strokeStyle = 'rgba(15,10,8,.6)'; for (let i = 0; i < 16; i++) { c.lineWidth = 1 + hash(i + v) * 4; const x = 80 + hash(i * 3 + v) * 320, y = 600 + hash(i * 5 + v) * 200; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + 15, y + 60, x - 8 + 30 * hash(i), y + 130 + 90 * hash(i + 2)); c.stroke(); }
});
const DOORS = [[-1, -3.4], [1, -5.2], [-1, -8.2], [1, -10.9], [-1, -14.2], [1, -17], [-1, -20.5], [1, -24]], frame = mat(4, [.13, .15, .13]);
let bellLamp;
DOORS.forEach(([s, z], i) => {
  const g = new THREE.Group(); g.position.set(s * (X - .012), 0, z); g.rotation.y = -s * Math.PI / 2; scene.add(g);
  add(plane(.98, 2.08), mat(3, [1, 1, 1], { map: doorTex(TEXT.doors[i], i * 7) }), 0, 1.04, .01, g);
  add(box(.09, 2.16, .09), frame, -.535, 1.08, .02, g); add(box(.09, 2.16, .09), frame, .535, 1.08, .02, g); add(box(1.16, .09, .09), frame, 0, 2.13, .02, g);
  const l = add(box(.13, .08, .07), mat(5, [.16, .05, .04]), 0, 2.27, .04, g); if (i === 3) bellLamp = l.material;
});
const signT = tex(640, 300, (c, w, h) => { c.fillStyle = '#d9dcb8'; c.fillRect(0, 0, w, h); c.fillStyle = '#1d4a38'; c.fillRect(0, 0, w, 22); c.textAlign = 'center'; c.font = 'bold 130px Liberation Sans, sans-serif'; c.fillText(TEXT.signBig, w / 2, 165); c.font = '44px Loma, Garuda, Noto Sans Thai, sans-serif'; c.fillText(TEXT.signSmall, w / 2, 248); });
add(plane(.86, .40), mat(3, [1, 1, 1], { map: signT }), -X + .02, 1.78, -1.95).rotation.y = Math.PI / 2;
// notices on the wall
for (const [s, z, w, h] of [[1, -3.1, .3, .42], [1, -7.6, .42, .3], [-1, -11.2, .3, .42], [1, -14.4, .3, .42]])
  add(plane(w, h), mat(3, [1, 1, 1], { map: tex(200, 260, (c, a, b) => { c.fillStyle = '#b9b898'; c.fillRect(0, 0, a, b); c.fillStyle = '#39463c'; c.fillRect(14, 14, a - 28, 30); for (let i = 0; i < 11; i++) c.fillRect(16, 64 + i * 16, 90 + 76 * hash(i + z), 5); }) }), s * (X - .01), 1.55, z).rotation.y = -s * Math.PI / 2;

// end doors: two moonlit windows
add(plane(1.9, 2.25), mat(4, [.10, .12, .11]), 0, 1.12, END + .02);
const moon = mat(5, [0, 0, 0], { emit: [.16, .34, .55] });
for (const s of [-1, 1]) { add(plane(.3, .62), moon, s * .42, 1.5, END + .04); add(box(.02, .62, .02), dark, s * .42, 1.5, END + .06); add(box(.3, .02, .02), dark, s * .42, 1.5, END + .06); }

// wall behind the operator
add(plane(2 * X, HT), mat(0), 0, HT / 2, 3.98); add(plane(1.9, 2.25), mat(4, [.10, .12, .11]), 0, 1.12, 3.95);

// ceiling lamps
const LZ = [-2.6, -7.9, -13.2, -18.6, -24.2], LK = [1, 1, .8, .9, .7], tubes = LZ.map((z, i) => {
  const g = new THREE.Group(); g.position.set(0, HT - .06, z); scene.add(g); add(box(.3, .06, 1.2), dark, 0, 0, 0, g);
  const m = mat(5); if (i === 1) { g.rotation.x = -.3; g.position.y -= .18; rod([0, .2, -.5], [0, 0, -.5], .006, dark, g); }
  for (const s of [-.07, .07]) { const t = add(new THREE.CylinderGeometry(.018, .018, 1.1, 8), m, s, -.05, 0, g); t.rotation.x = Math.PI / 2; } return m; });

// gurney against the left wall
{ const g = new THREE.Group(); if (BED) g.position.set(.12, 0, -11.95); else { g.position.set(-.92, 0, -6.1); g.rotation.y = .06; } scene.add(g);
  add(box(.6, .1, 1.75), mat(4, [.32, .34, .29]), 0, .78, 0, g); add(box(.62, .04, 1.8), metal, 0, .7, 0, g); add(box(.5, .1, .32), mat(4, [.42, .42, .36]), 0, .87, -.66, g);
  add(box(.02, .42, .9), mat(7, [.38, .39, .33]), .31, .55, .2, g);
  for (const x of [-.26, .26]) for (const z of [-.75, .75]) { rod([x, .7, z], [x * .9, .1, z], .016, metal, g); const w = add(new THREE.CylinderGeometry(.06, .06, .03, 14), dark, x * .9, .06, z, g); w.rotation.z = Math.PI / 2; }
  for (const x of [-.31, .31]) rod([x, 1.02, -.8], [x, 1.02, .1], .012, metal, g); }
// IV stand
{ const g = new THREE.Group(); g.position.set(.98, 0, -8.6); scene.add(g); rod([0, .08, 0], [0, 1.95, 0], .012, metal, g); rod([-.16, 1.95, 0], [.16, 1.95, 0], .008, metal, g);
  for (let i = 0; i < 4; i++) rod([0, .09, 0], [.25 * Math.cos(i * 1.57 + .4), .03, .25 * Math.sin(i * 1.57 + .4)], .012, metal, g); add(box(.11, .2, .04), mat(4, [.42, .46, .40]), -.15, 1.8, 0, g); rod([-.15, 1.7, 0], [-.05, .8, .08], .004, dark, g); }
// wheelchair
const chair = new THREE.Group(); scene.add(chair);
{ const blk = mat(4, [.06, .06, .055]); for (const s of [-.3, .3]) { const t = add(new THREE.TorusGeometry(.29, .016, 8, 32), dark, s, .3, 0, chair); t.rotation.y = Math.PI / 2; const t2 = add(new THREE.TorusGeometry(.24, .008, 6, 32), metal, s * 1.12, .3, 0, chair); t2.rotation.y = Math.PI / 2;
    for (let i = 0; i < 6; i++) { const a = i * Math.PI / 6; rod([s, .3 + .28 * Math.cos(a), .28 * Math.sin(a)], [s, .3 - .28 * Math.cos(a), -.28 * Math.sin(a)], .003, metal, chair); }
    const f = add(new THREE.TorusGeometry(.075, .014, 6, 18), dark, s * .85, .09, .4, chair); f.rotation.y = Math.PI / 2;
    rod([s * .8, .48, -.22], [s * .8, 1, -.3], .013, metal, chair); rod([s * .8, 1, -.3], [s * .8, 1, -.42], .016, blk, chair); rod([s * .8, .72, -.24], [s * .8, .72, .2], .018, blk, chair); rod([s * .8, .72, .2], [s * .8, .15, .46], .011, metal, chair); add(box(.17, .015, .14), metal, s * .45, .14, .52, chair); }
  add(box(.48, .04, .44), blk, 0, .48, 0, chair); add(box(.48, .46, .025), blk, 0, .76, -.26, chair).rotation.x = -.13; }

// ---------- story 2: covered body, fallen sheet, heart monitor ----------
let sheets, screenT, sctx, screenM;
if (BED) {
  const bump = (x, z, cx, cz, rx, rz, p = 4) => Math.exp(-(Math.abs((x - cx) / rx) ** p + Math.abs((z - cz) / rz) ** p));
  const cloth = (w, l, h, c = [.50, .53, .47]) => { const g = new THREE.PlaneGeometry(w, l, 110, 200); g.rotateX(-Math.PI / 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, h(p.getX(i), p.getZ(i))); g.computeVertexNormals(); const m = add(g, mat(10, c), 0, 0, 0); m.visible = false; return m; };
  const edge = (x, z, top) => { const d = Math.max(Math.abs(x) - .31, 0) + Math.max(z - .9, 0), f = .025 * Math.sin(z * 23 + 3 * Math.sin(z * 5)) + .02 * Math.sin(x * 31 + z * 4); return top - Math.min(d * 3.2, .5) + f * clamp(d * 9) + .006 * Math.sin(x * 40 + z * 17); };
  const legs = (x, z) => .13 * (bump(x, z, -.1, .35, .085, .55) + bump(x, z, .1, .35, .085, .55)) + .17 * (bump(x, z, -.1, .82, .07, .07) + bump(x, z, .1, .82, .07, .07));
  sheets = { lying: cloth(.98, 1.95, (x, z) => edge(x, z, .86) + legs(x, z) * .8 + .22 * bump(x, z, 0, -.25, .22, .36) + .27 * bump(x, z, 0, -.73, .095, .115, 3)),
    sitting: cloth(.98, 1.95, (x, z) => edge(x, z, .86) + legs(x, z)),
    empty: cloth(1.3, 1.0, (x, z) => { const r = Math.hypot(x / .6, z / .45); return .012 + .20 * Math.exp(-r * r * 2.2) * (1 + .5 * Math.sin(x * 14 + 4 * Math.sin(z * 9)) + .35 * Math.sin(z * 19 + x * 7)) * (r < 1.1 ? 1 : 0) - .05 * ss(.7, 1.1, r); }, [.80, .84, .76]) };
  { // the sitting body: head and shoulders under the sheet, as a draped surface of revolution
    const prof = [[.34, .80], [.315, .92], [.285, 1.06], [.262, 1.2], [.25, 1.32], [.235, 1.40], [.19, 1.455], [.128, 1.495], [.112, 1.54], [.116, 1.60], [.108, 1.67], [.078, 1.725], [.035, 1.752], [.001, 1.757]].map(p => new THREE.Vector2(...p));
    const g = new THREE.LatheGeometry(new THREE.SplineCurve(prof).getPoints(90), 120), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(x, z), lo = clamp((1.47 - y) / .6), head = ss(1.45, 1.52, y), f = 1 + lo * (.07 * Math.sin(a * 8 + y * 3) + .045 * Math.sin(a * 15 - y * 5)) + .02 * Math.sin(a * 5 + y * 22);
      const eye = head * .022 * (Math.exp(-(((Math.abs(x) - .04) / .022) ** 2) - (((y - 1.625) / .022) ** 2)) + 1.1 * Math.exp(-((x / .02) ** 2) - (((y - 1.555) / .024) ** 2))) * (z > 0 ? 1 : 0); // sheet sucked into eyes and mouth
      p.setXYZ(i, x * f + .03 * head, y - .02 * head * Math.abs(z) * 4, z * f * mix(.66, 1.02, head) - eye + .035 * head); }
    g.computeVertexNormals(); add(g, mat(10, [.50, .53, .47]), 0, 0, -.40, sheets.sitting); }
  for (const k of ['lying', 'sitting']) sheets[k].position.set(.12, 0, -11.95); sheets.empty.position.set(-.55, 0, -10.75); sheets.empty.rotation.y = .5;
  const g = new THREE.Group(); g.position.set(.92, 0, -11.9); g.rotation.y = -.5; scene.add(g); rod([0, .05, 0], [0, 1.2, 0], .02, metal, g); add(box(.42, .04, .36), dark, 0, .06, 0, g);
  add(box(.44, .34, .24), mat(4, [.34, .35, .30]), 0, 1.35, 0, g); const c = document.createElement('canvas'); c.width = 384; c.height = 272; sctx = c.getContext('2d'); screenT = new THREE.CanvasTexture(c);
  screenM = mat(9, [1, 1, 1], { map: screenT, emit: [2.2, 2.2, 2.2] }); add(plane(.36, .255), screenM, 0, 1.36, .122, g); rod([-.15, 1.25, .1], [-.62, .95, .1], .005, dark, g); rod([-.1, 1.22, .1], [-.6, .98, -.2], .005, dark, g);
}
function drawScreen(t) { const c = sctx; c.fillStyle = '#020604'; c.fillRect(0, 0, 384, 272); if (T.screenOn(t)) { c.strokeStyle = '#0c2a1a'; c.lineWidth = 1; for (let i = 0; i < 384; i += 32) { c.beginPath(); c.moveTo(i, 0); c.lineTo(i, 272); c.moveTo(0, i); c.lineTo(384, i); c.stroke(); }
    c.strokeStyle = '#4dffa0'; c.lineWidth = 5; c.beginPath(); for (let x = 0; x <= 270; x++) { const y = 130 - 85 * T.ecg(t - (270 - x) / 270 * 2.6); x ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke();
    const fl = T.flatline(t), n = T.beats.filter(b => b <= t), hr = fl ? 0 : n.length > 1 ? Math.round(60 / (n.at(-1) - n.at(-2))) : 62; c.textAlign = 'right'; c.font = 'bold 62px Liberation Sans'; c.fillStyle = fl ? (t % .6 < .35 ? '#ff4030' : '#300805') : '#4dffa0'; c.fillText(hr, 376, 84); c.fillStyle = '#54c8ff'; c.font = 'bold 42px Liberation Sans'; c.fillText(fl ? '--' : 97, 376, 170);
    c.textAlign = 'left'; if (fl) { c.fillStyle = '#ff4030'; c.font = 'bold 34px Liberation Sans'; c.fillText('ASYSTOLE', 16, 244); } } screenT.needsUpdate = true; }

// ---------- the patient ----------
const fig = new THREE.Group(); scene.add(fig);
const skin = mat(6, [.58, .60, .50]), faceM = mat(6, [.66, .68, .58], { face: 1 }), gownM = mat(7, [.50, .55, .47]), hairM = mat(8);
let arms = [], neck;
{ const prof = [[.27, .32], [.262, .45], [.235, .7], [.205, .95], [.18, 1.15], [.178, 1.3], [.19, 1.45], [.185, 1.56], [.14, 1.64], [.065, 1.69], [.05, 1.70]].map(p => new THREE.Vector2(...p));
  const g = new THREE.LatheGeometry(new THREE.SplineCurve(prof).getPoints(40), 72), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(x, z), lo = clamp((1.45 - y) / 1.1);
    const k = 1 + lo * (.10 * Math.sin(a * 9 + y * 2) + .05 * Math.sin(a * 17 - y * 4)); p.setXYZ(i, x * k * mix(1.16, .95, lo), y + (y < .36 ? .05 * Math.sin(a * 5) + .03 * Math.sin(a * 13) : 0), z * k * .72); }
  g.computeVertexNormals(); add(g, gownM, 0, 0, 0, fig);
  for (const s of [-1, 1]) { rod([s * .09, .42, 0], [s * .10, .06, 0], .045, skin, fig, .036); const f = add(new THREE.SphereGeometry(.05, 12, 8), skin, s * .11, .035, .06, fig); f.scale.set(.9, .6, 2);
    const a = new THREE.Group(); a.position.set(s * .2, 1.56, 0); fig.add(a); add(new THREE.SphereGeometry(.062, 14, 10), gownM, 0, 0, 0, a); rod([0, 0, 0], [s * .045, -.24, 0], .058, gownM, a, .07);
    rod([s * .03, -.15, 0], [s * .06, -.42, 0], .034, skin, a, .03);
    const el = new THREE.Group(); el.position.set(s * .06, -.42, 0); a.add(el); add(new THREE.SphereGeometry(.036, 10, 8), skin, 0, 0, 0, el); rod([0, 0, 0], [0, -.44, .03], .034, skin, el, .022);
    const h = add(new THREE.SphereGeometry(.042, 12, 8), skin, 0, -.49, .035, el); h.scale.set(.5, 1.25, 1);
    for (let i = 0; i < 4; i++) { const z = .005 + i * .02, L = [.13, .16, .155, .12][i]; rod([0, -.53, z], [-s * .012, -.53 - L * .55, z + .012], .0095, skin, el, .008); rod([-s * .012, -.53 - L * .55, z + .012], [-s * .03, -.53 - L, z + .008], .008, skin, el, .004); }
    rod([-s * .01, -.47, .06], [-s * .035, -.56, .085], .009, skin, el, .005); arms.push([a, el, s]); }
  rod([0, 1.64, 0], [0, 1.80, .012], .05, skin, fig, .042);
  neck = new THREE.Group(); neck.position.set(0, 1.76, 0); fig.add(neck);
  const hd = new THREE.SphereGeometry(1, 48, 40), hp = hd.attributes.position; // skull: narrow jaw, sunken cheeks
  for (let i = 0; i < hp.count; i++) { let x = hp.getX(i), y = hp.getY(i), z = hp.getZ(i); const jaw = clamp(-y), ck = Math.exp(-((y + .35) ** 2) / .05); x *= .092 * (1 - .34 * jaw - .1 * ck); z = z * .108 + (z > 0 ? .012 * Math.exp(-((y + .05) ** 2) / .02 - (x / .016) ** 2) : 0); hp.setXYZ(i, x, y * .132, z); }
  hd.computeVertexNormals(); const head = add(hd, faceM, 0, .13, .02, neck);
  const cap = add(new THREE.SphereGeometry(1, 32, 20, 0, 6.2832, 0, 1.45), hairM, 0, .145, .008, neck); cap.scale.set(.103, .136, .114); cap.rotation.x = -.38;
  for (let i = 0; i < 150; i++) { const a = mix(-2.95, 2.95, i / 149), fr = Math.abs(a) < .8; if (fr && hash(i) > .15) continue; // thin curtain over the face
    const r = .101 + .012 * hash(i + 5), x = Math.sin(a), z = Math.cos(a), L = .34 + .22 * hash(i + 9), jx = (hash(i + 3) - .5) * (fr ? .11 : .05);
    const c = new THREE.CatmullRomCurve3([v3(x * .05, .268, .0 + z * .05), v3(x * r * .93, .215, z * r + .012), v3(x * r * 1.08, .11, z * (r + .02) + .018), v3(x * r * 1.12 + jx, -.04, z * (r + .012) + .012), v3(x * r * 1.15 + jx * 1.6, .17 - L, z * (r + .02) + .01)]);
    add(new THREE.TubeGeometry(c, 14, fr ? .0016 + .0022 * hash(i + 2) : .003 + .009 * hash(i + 2), 5), hairM, 0, 0, 0, neck); } }

// ---------- OSD ----------
const oc = document.createElement('canvas'); oc.width = W; oc.height = H; const ox = oc.getContext('2d'), osdT = new THREE.CanvasTexture(oc);
const p2 = n => String(Math.floor(n)).padStart(2, '0');
function osd(t, f, zoom) {
  ox.clearRect(0, 0, W, H); const P = portrait ? 1.25 : 1, s = 27 * K * P, mx = (portrait ? 75 : 108) * K, top = (portrait ? 210 : 92) * K, bot = H - (portrait ? 300 : 96) * K;
  const tx = (str, x, y, c = '#f4f4ee', z = s, al = 'left') => { ox.font = `bold ${z}px "Liberation Mono", monospace`; ox.textAlign = al; ox.fillStyle = c; ox.fillText(str, x, y); };
  if (T.isBlue(t)) { if (t < 1) { tx('PLAY', mx, top, '#f4f4ee', s * 1.5); ox.beginPath(); const x = mx + s * 4.3; ox.moveTo(x, top - s); ox.lineTo(x + s, top - s * .5); ox.lineTo(x, top); ox.fill(); } else if (t > B.end + .25) { tx('STOP', mx, top, '#f4f4ee', s * 1.5); ox.fillRect(mx + s * 4.3, top - s, s, s); } return; }
  const blink = t % 1 < .55 || t > B.lunge; if (blink) { ox.fillStyle = '#ff2438'; ox.beginPath(); ox.arc(mx + s * .35, top - s * .33, s * .36, 0, 7); ox.fill(); }
  tx('REC  SP', mx + s, top); tx(`0:00:${p2(t)}:${p2(f % 30)}`, mx, top + s * 1.35);
  const c = TEXT.clock, sec = c[0] * 3600 + c[1] * 60 + c[2] + t; tx(TEXT.date, mx, bot - s * 1.3); tx(`AM ${p2(sec / 3600)}:${p2(sec / 60 % 60)}:${p2(sec % 60)}`, mx, bot);
  tx('12BIT  STEREO', W - mx, bot, '#f4f4ee', s * .8, 'right');
  const bars = t < 20 ? 3 : t < 35.5 ? 2 : 1, bw = s * 2.3, bh = s * .85, bx = W - mx - bw, by = top - bh; ox.strokeStyle = '#f4f4ee'; ox.lineWidth = 3 * K; ox.strokeRect(bx, by, bw, bh); ox.fillStyle = '#f4f4ee'; ox.fillRect(bx + bw + 2 * K, by + bh * .3, 5 * K, bh * .4);
  ox.fillStyle = bars > 1 ? '#f4f4ee' : '#ff2438'; if (bars > 1 || t % .7 < .45) for (let i = 0; i < bars; i++) ox.fillRect(bx + bw * (.07 + i * .3), by + bh * .2, bw * .25, bh * .6);
  if (T.isNight(t)) tx('NIGHTSHOT', W - mx, top + s * 1.25, '#67f58c', s * .95, 'right'); if (zoom > 1.04) tx(`ZOOM x${zoom.toFixed(1)}`, W - mx, top + s * 2.3, '#f4f4ee', s * .78, 'right');
  if (af(t) > .15) tx('[AF]', W - mx, top + s * 3.3, '#f3dd7a', s * .8, 'right');
  ox.strokeStyle = 'rgba(244,244,238,.5)'; ox.lineWidth = 2 * K; const x = W / 2, y = H / 2, a = 9 * K, b = 24 * K; for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { ox.beginPath(); ox.moveTo(x + i * a, y + j * a); ox.lineTo(x + i * b, y + j * b); ox.stroke(); }
}
const pulse = (t, c, w) => 1 - ss(0, w, Math.abs(t - c));
const af = t => BED ? Math.max(...T.afTimes.map(([c, w]) => pulse(t, c, w))) : Math.max(pulse(t, 11.9, .45), pulse(t, 14, .45), pulse(t, B.night + .25, .6), pulse(t, 33.25, .5), pulse(t, B.lights + .2, .35), pulse(t, 41.5, .35), 0);

// ---------- post chain ----------
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(); quad.frustumCulled = false; qs.add(quad);
const pm = (f, u) => new THREE.ShaderMaterial({ vertexShader: QUAD, fragmentShader: f, uniforms: u, depthTest: false });
const blurM = pm(BLUR, { uT: { value: null }, uD: { value: new THREE.Vector2() }, uCut: { value: 0 } });
const toneM = pm(TONE, { uT: { value: rtMain.texture }, uB: { value: rtA.texture }, uExp: { value: 1 } });
const U = { uT: { value: rtTone.texture }, uO: { value: osdT }, uRes: { value: new THREE.Vector2(W, H) }, uPx: { value: K * 2 } };
for (const k of ['uTime', 'uG', 'uNight', 'uBlue', 'uGrain', 'uBlurAF']) U[k] = { value: 0 };
const postM = pm(POST, U), pass = (m, t) => { quad.material = m; R.setRenderTarget(t); R.render(qs, ortho); };
const cam = new THREE.PerspectiveCamera(60, W / H, .04, 60);

window.renderFrame = f => {
  const t = f / T.FPS, night = T.isNight(t), pw = T.power(t), g = T.glitch(t), z = -T.walk(t), ph = T.stepPhase(t) * Math.PI;
  // camera operator
  const fear = ss(20, 42, t), run = ss(B.lights + .4, 38.9, t) * (1 - ss(41, 42, t)), amp = BED ? .022 : mix(.022, .05, run);
  let yaw = .035 * vnoise(t * .7) + .012 * vnoise(t * 2.9), pitch = -.045 + .022 * vnoise(t * .8 + 40) + .01 * vnoise(t * 3.3 + 9), roll = .018 * vnoise(t * .6 + 80) + .012 * Math.sin(ph) * (1 + 2 * run);
  yaw += -.66 * ss(B.bell + .25, B.bell + .8, t) * (1 - ss(B.turn, B.turn + .35, t)) + .38 * pulse(t, 2.0, .9) * .5; yaw += .10 * Math.sin((t - 19.2) * 1.5) * ss(18.8, 19.6, t) * (1 - ss(22.6, 23.6, t));
  const sh = .004 + .010 * fear + .03 * (t > B.lights ? pulse(t, B.lights + .15, .6) : 0) + (t > B.lunge ? .035 : 0); yaw += sh * vnoise(t * 11); pitch += sh * vnoise(t * 12 + 30);
  pitch += .07 * ss(33.3, 34.2, t) * (1 - ss(B.lights + .3, 39, t)) + .10 * ss(B.lunge + .4, B.lunge + .8, t);
  const d = BED ? T.direct(t) : null;
  if (d) { const s = .004 + .012 * ss(15, 38, t) + (t > B.lunge && t < B.fall + .3 ? .03 : 0), still = t > B.fall + .4 ? .25 : 1;
    yaw = d.yaw + (.03 * vnoise(t * .7) + .01 * vnoise(t * 2.9) + s * vnoise(t * 11)) * still; pitch = d.pitch + (.02 * vnoise(t * .8 + 40) + .009 * vnoise(t * 3.3 + 9) + s * vnoise(t * 12 + 30)) * still; roll = d.roll + .016 * vnoise(t * .6 + 80) * still + (t < B.fall ? .012 * Math.sin(ph) : 0); }
  const zoom = d ? d.zoom : lerpKeysZoom(t); cam.fov = 2 * Math.atan(Math.tan((portrait ? 84 : 56) * Math.PI / 360) / zoom) * 180 / Math.PI; cam.updateProjectionMatrix();
  cam.position.set(.04 * Math.sin(ph) + .05 * vnoise(t * .4 + 3), (d ? d.y : 1.56) + (d && t > B.fall ? 0 : amp * Math.abs(Math.sin(ph))), z); cam.rotation.set(pitch, yaw, roll, 'YXZ'); cam.updateMatrixWorld();
  S.uCam.value.copy(cam.position); cam.getWorldDirection(S.uFwd.value);
  // lights
  LZ.forEach((lz, i) => { const fl = i === 1 ? .75 + .35 * vnoise(t * 17) * (hash(Math.floor(t * 9)) > .6 ? 1 : .15) : 1, I = pw * LK[i] * fl; S.uLP.value[i].set(0, 2.5, lz); S.uLC.value[i].set(.62, 1, .72).multiplyScalar(1.5 * I); tubes[i].uniforms.uEmit.value.set(.75, 1, .8).multiplyScalar(4.5 * I + .01); });
  S.uLP.value[5].set(0, 1.5, END + .7); S.uLC.value[5].set(.22, .5, .9).multiplyScalar(1.7);
  const call = !BED && t > B.bell && t < B.night ? (t - B.bell) % .9 < .5 ? 1 : .06 : 0; S.uLP.value[6].set(1.16, 2.2, -10.9); S.uLC.value[6].set(1, .09, .05).multiplyScalar(.85 * call); bellLamp.uniforms.uEmit.value.set(3.2, .3, .15).multiplyScalar(call);
  if (d) { drawScreen(t); const on = T.screenOn(t), nb = T.beats.reduce((a, b) => Math.max(a, t >= b ? Math.exp(-(t - b) / .1) : 0), 0), fl = T.flatline(t);
    S.uLP.value[6].set(.72, 1.38, -11.45); S.uLC.value[6].set(...(fl && t % .6 < .35 ? [.5, .28, .18] : [.10, .46, .30])).multiplyScalar(on ? .55 + .6 * nb : 0); screenM.uniforms.uEmit.value.setScalar(on ? 2.2 : .3); for (const k in sheets) sheets[k].visible = k === T.bedState(t); }
  S.uIR.value = night ? 1 : 0; S.uTorch.value = night ? 1 : t > B.lights ? mix(.5, 1.5, ss(B.lunge, B.lunge + .3, t)) : mix(.3, 2.0, ss(B.blackout, B.blackout + .8, t)); if (d) S.uTorch.value = d.torch; S.uTC.value.set(...(night ? [2.6, 2.6, 2.6] : [1, .92, .74]));
  // wheelchair: parked at the wall, then in the middle of the corridor, then gone
  const moved = t > B.bell + 1; chair.visible = BED || !night && t < B.night; chair.position.set(moved ? mix(.28, -.02, ss(14.2, 16.6, t)) : -.95, 0, moved ? -12.2 : -12.6); chair.rotation.y = moved ? mix(1.5, .12, ss(14.2, 16.6, t)) : 1.2;
  if (BED) { chair.position.set(-.95, 0, -5.4); chair.rotation.y = 1.2; }
  // the patient
  if (d) poseFromScript(d, t, pitch, yaw, roll); else {
  const fz = T.figureZ(t); fig.visible = fz !== null && !T.isBlue(t); S.uFigZ.value = fig.visible ? fz : 99; const near = t > B.jump[2];
  const lu = ss(B.lunge, B.lunge + .7, t), tw = t > 39.5 ? 1 : 0, j = tw * (hash(Math.floor(t * 15)) > .62 ? 1 : 0) * (hash(Math.floor(t * 30)) - .5);
  const fx = mix(near ? .05 : .12, cam.position.x, lu); S.uFigX.value = fx; fig.position.set(fx + .04 * Math.sin(t * 31) * lu * (1 - ss(43.3, 43.5, t)) + j * .05, -.24 * lu, fz ?? 99); fig.rotation.set(.10 * lu, .05 * Math.sin(t * .5) + j * .3, .012 * Math.sin(t * .9) + .07 * Math.sin(t * 24) * lu);
  const tilt = .10 + .55 * ss(B.tilt, B.tilt + 2.6, t); neck.rotation.set(mix(.30, -.02, ss(35.4, 36.6, t)) * (1 - ss(B.lights - .2, B.lights, t)) - .06 * lu, j * .8, -tilt * (1 - .6 * lu) + j * .9);
  for (const [a, el, s] of arms) { a.rotation.set(-1.28 * lu + .03 * Math.sin(t + s), 0, s * (.03 + .16 * lu) + j * .2 * s); el.rotation.set(-.12 - .25 * lu, 0, -s * .05); }
  if (lu > 0) { // the operator cannot look away: lock on to the face
    fig.updateMatrixWorld(true); const h = neck.localToWorld(v3(0, .11, .05)).sub(cam.position), k = ss(B.lunge + .5, B.lunge + .95, t) * .9;
    cam.rotation.set(mix(pitch, Math.atan2(h.y, Math.hypot(h.x, h.z)), k), mix(yaw, Math.atan2(-h.x, -h.z), k), roll, 'YXZ'); cam.updateMatrixWorld(); cam.getWorldDirection(S.uFwd.value); }
  S.uTilt.value = tilt * (1 - .6 * lu);
  S.uMouth.value = ss(36.4, 37.6, t) * .35 + .85 * lu; }
  // exposure: the cheap auto-gain of an old camcorder
  const ex = d ? d.exp : night ? 2.3 : t > B.lights ? mix(4.2, 2.1, ss(B.lights, B.lights + .7, t)) : mix(2.3, 3.3, ss(B.blackout, B.blackout + 1.6, t));
  const V = { uTime: t, uG: g, uNight: +night, uBlue: +T.isBlue(t), uGrain: night ? .16 : (d ? T.power(t) < .01 : t > B.blackout && t < B.night) ? .12 : .075, uBlurAF: af(t) }; for (const k in V) U[k].value = V[k];
  toneM.uniforms.uExp.value = ex; osd(t, f, zoom); osdT.needsUpdate = true;
  if (!T.isBlue(t)) { S.uRefl.value = null; S.uMirror.value = 1; floor.visible = false; S.uRes.value.set(SW, SH); R.setRenderTarget(rtRefl); R.render(scene, cam); S.uRefl.value = rtRefl.texture; S.uMirror.value = 0; floor.visible = true; R.setRenderTarget(rtMain); R.render(scene, cam);
    blurM.uniforms.uT.value = rtMain.texture; blurM.uniforms.uCut.value = .32; blurM.uniforms.uD.value.set(5 / SW, 0); pass(blurM, rtB); blurM.uniforms.uT.value = rtB.texture; blurM.uniforms.uCut.value = 0; blurM.uniforms.uD.value.set(0, 5 / SH); pass(blurM, rtA); pass(toneM, rtTone); }
  pass(postM, null); return R.domElement.toDataURL('image/jpeg', .94);
};
// pose the patient from a story's direct() result, and lock the camera to the face when it asks
function poseFromScript(d, t, pitch, yaw, roll) {
  const f = d.fig; fig.visible = !!f && !T.isBlue(t); S.uFigZ.value = 99; S.uTilt.value = 0; S.uHang.value = 0; if (!f) return;
  if (f.stand) { S.uFigZ.value = f.z; S.uFigX.value = f.x; }
  fig.position.set(f.x, f.y, f.z); fig.rotation.set(f.rx, f.ry, 0); if (f.flip) fig.rotateY(Math.PI); neck.rotation.set(...f.neck);
  for (const [a, el, s] of arms) { a.rotation.set(f.fwd, 0, s * f.out); el.rotation.set(f.el, 0, -s * .05); }
  S.uMouth.value = f.mouth; S.uHang.value = f.hang; if (f.stand) S.uTilt.value = -f.neck[2];
  if (d.lock > 0) { fig.updateMatrixWorld(true); const h = neck.localToWorld(v3(0, .15, .08)).sub(cam.position), k = d.lock * .92, turn = Math.round(yaw / (2 * Math.PI)) * 2 * Math.PI;
    cam.rotation.set(mix(pitch, Math.atan2(h.y, Math.hypot(h.x, h.z)), k), mix(yaw, turn + Math.atan2(-h.x, -h.z), k), roll, 'YXZ'); cam.updateMatrixWorld(); cam.getWorldDirection(S.uFwd.value); }
}
function lerpKeysZoom(t) { return T.lerpKeys([[27, 1], [30.3, 1.3], [33, 1.45], [34.5, 1.6], [37.9, 1.7], [38.05, 1.45], [38.9, 1]], t); }
window.ready = true;
