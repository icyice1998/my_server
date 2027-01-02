"""python voice.py --topic kidney --lang th|en --out DIR [--speed 1.1] [--own DIR]
Writes DIR/voice.wav and DIR/timeline.json (when every line and caption starts).
--own DIR uses your own recordings, one per line, named <id>.wav, instead of the offline voice."""
import argparse, difflib, glob, json, os, re, numpy as np, soundfile as sf, sherpa_onnx as so
p = argparse.ArgumentParser(); p.add_argument('--topic', default='kidney'); p.add_argument('--lang', default='th', choices=['th', 'en']); p.add_argument('--out', required=True); p.add_argument('--speed', type=float); p.add_argument('--own'); p.add_argument('--gap', type=float, default=.22); a = p.parse_args()
here = os.path.dirname(os.path.abspath(__file__)); V = here + '/voices/'; SR = 48000; topic = json.load(open(f'{here}/topic-{a.topic}.json')); os.makedirs(a.out, exist_ok=True)
def resample(x, sr): return x if sr == SR else np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype('float32')
if a.lang == 'th':
    m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=V + 'vits-mms-tha/model.onnx', tokens=V + 'vits-mms-tha/tokens.txt'), num_threads=4); sid, speed = 0, a.speed or 1.12
else:
    k = V + 'kokoro-en-v0_19/'; m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=k + 'model.onnx', voices=k + 'voices.bin', tokens=k + 'tokens.txt', data_dir=k + 'espeak-ng-data'), num_threads=4); sid, speed = 6, a.speed or 1.05
tts = None if a.own else so.OfflineTts(so.OfflineTtsConfig(model=m)); z = V + 'sherpa-onnx-zipformer-thai-2024-06-20/'; asr = None
if a.lang == 'th' and os.path.isdir(z):
    f = lambda k: glob.glob(z + k + '*.int8.onnx')[0]; asr = so.OfflineRecognizer.from_transducer(encoder=f('encoder'), decoder=f('decoder'), joiner=f('joiner'), tokens=z + 'tokens.txt', num_threads=4)
def spoken(s):  # the Thai voice knows neither sara am as one letter, nor the repeat mark
    s = s.replace('*', '').replace('|', ' ')
    return re.sub(r'(\S+) ?ๆ', r'\1\1', s).replace('ำ', 'ํา') if a.lang == 'th' else s
def trim(x):
    e = np.convolve(np.abs(x), np.ones(480) / 480, 'same'); i = np.where(e > .012 * max(1e-6, np.abs(x).max()) / .5)[0]; return x[max(0, i[0] - 1200):i[-1] + 2400]
def starts(x, chunks):  # when each caption begins: by letter count, corrected by what the recogniser hears
    clean = [spoken(c).replace(' ', '') for c in chunks]; n = np.cumsum([0] + [len(c) for c in clean]); D = len(x) / SR; guess = [float(D * v / n[-1]) for v in n[:-1]]
    if not asr: return guess, None
    s = asr.create_stream(); s.accept_waveform(SR, x); asr.decode_stream(s); r = s.result; heard, at = '', []
    for tok, t in zip(r.tokens, r.timestamps):
        for ch in tok.replace(' ', ''): heard += ch; at.append(t)
    full = ''.join(clean); M = difflib.SequenceMatcher(None, full, heard, autojunk=False); mp = {b.a + i: at[b.b + i] for b in M.get_matching_blocks() for i in range(b.size)}
    out = [0.0]
    for k in range(1, len(chunks)):
        near = [mp[j] for j in range(n[k], n[k] + 4) if j in mp]; t = near[0] - .06 if near else guess[k]; out.append(float(np.clip(t if abs(t - guess[k]) < .8 else guess[k], out[-1] + .35, D - .2)))
    return out, M.ratio()
t, parts, lines = .15, [np.zeros(int(.15 * SR), 'float32')], []
for L in topic['lines']:
    chunks = L[a.lang].split('|')
    if a.own: x, sr = sf.read(f"{a.own}/{L['id']}.wav", dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
    else: g = tts.generate(spoken(L[a.lang]), sid=sid, speed=speed); x, sr = np.array(g.samples, 'float32'), g.sample_rate
    x = trim(resample(x, sr)); x = x / np.abs(x).max() * .8; st, score = starts(x, chunks); D = len(x) / SR
    lines.append({'id': L['id'], 't': round(t, 3), 'end': round(t + D + a.gap, 3), 'caps': [{'t': round(t + s, 3), 'text': c} for s, c in zip(st, chunks)]})
    print(f"{L['id']:8} {t:6.2f} {D:5.2f}s", '' if score is None else f'heard {score:.0%}', [round(s, 2) for s in st]); parts += [x, np.zeros(int(a.gap * SR), 'float32')]; t += len(x) / SR + int(a.gap * SR) / SR
parts.append(np.zeros(int(.5 * SR), 'float32')); w = np.concatenate(parts); sf.write(a.out + '/voice.wav', w, SR, subtype='PCM_16'); json.dump({'topic': a.topic, 'lang': a.lang, 'dur': round(len(w) / SR, 3), 'lines': lines, 'labels': topic['labels']}, open(a.out + '/timeline.json', 'w'), ensure_ascii=False, indent=1); print('total', round(len(w) / SR, 2), 's')
