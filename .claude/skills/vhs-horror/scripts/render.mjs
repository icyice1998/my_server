// node render.mjs --out DIR [--story bed] [--portrait] [--stills 3,8.4,36] [--workers 4]
import http from 'http'; import fs from 'fs'; import path from 'path'; import { spawn } from 'child_process'; import { createRequire } from 'module';
import { FPS, DUR } from './timeline.js';
const require = createRequire(import.meta.url), { chromium } = require('playwright');
const a = process.argv, opt = (k, d) => a.includes(k) ? a[a.indexOf(k) + 1] : d;
const dir = import.meta.dirname, out = path.resolve(opt('--out', 'out')), portrait = a.includes('--portrait'), [w, h] = portrait ? [1080, 1920] : [1920, 1080], tag = portrait ? '9x16' : '16x9';
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => { const f = path.join(dir, path.normalize(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html')); if (!f.startsWith(dir) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': f.endsWith('.html') ? 'text/html' : 'text/javascript' }); r.end(fs.readFileSync(f)); }).listen(0, '127.0.0.1');
await new Promise(r => srv.on('listening', r));
const launch = async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage();
  p.setDefaultTimeout(180000); p.on('console', m => m.type() === 'error' && console.error(m.text())); p.on('pageerror', e => console.error(e)); await p.goto(`http://127.0.0.1:${srv.address().port}/?w=${w}&h=${h}&story=${opt('--story', '')}`); await p.waitForFunction('window.ready'); await p.evaluate(() => document.fonts.ready.then(() => 0)); return [b, p]; };
const shot = async (p, f) => Buffer.from((await p.evaluate(f => renderFrame(f), f)).split(',')[1], 'base64');
if (a.includes('--stills')) { const [b, p] = await launch(); for (const s of opt('--stills').split(',')) { const t0 = Date.now(); fs.writeFileSync(`${out}/still_${tag}_${s.padStart(5, '0')}.jpg`, await shot(p, Math.round(s * FPS))); console.log(s, Date.now() - t0, 'ms'); } await b.close(); }
else { const n = FPS * DUR, k = +opt('--workers', 4), parts = []; let done = 0; // every frame is a pure function of its number, so chunks can render in parallel
  await Promise.all(Array.from({ length: k }, async (_, i) => { const [b, p] = await launch(), file = `${out}/part_${tag}_${i}.mp4`; parts[i] = file;
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M', '-vf', 'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', file], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = Math.floor(n * i / k); f < Math.floor(n * (i + 1) / k); f++) { const d = await shot(p, f); if (!ff.stdin.write(d)) await new Promise(r => ff.stdin.once('drain', r)); if (++done % 100 === 0) console.log(`${done}/${n}`); }
    ff.stdin.end(); const code = await new Promise(r => ff.on('close', r)); if (code) throw new Error('ffmpeg ' + code); await b.close(); }));
  fs.writeFileSync(`${out}/list_${tag}.txt`, parts.map(p => `file '${p}'`).join('\n'));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', `${out}/list_${tag}.txt`, '-i', `${out}/audio.wav`, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', `${out}/vhs_${tag}.mp4`], { stdio: 'inherit' }); if (await new Promise(r => ff.on('close', r))) throw new Error('mux failed'); console.log(`${out}/vhs_${tag}.mp4`); }
srv.close();
