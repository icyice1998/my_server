"""Narration with local Kokoro (Apache-2.0). Writes voice.wav + timing.json.

Usage: python3 tts.py script.json outdir
script.json: {"voice": "bm_george", "speed": 1.0, "scenes": [{"id", "sentences": [{"say", "captions": [..]}]}]}
"""
import json, os, sys, urllib.request
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.cache/kokoro"))
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
GAP_SENT, GAP_SCENE, LEAD, TAIL = 0.30, 0.55, 0.35, 1.2


def ensure_models():
    os.makedirs(MODEL_DIR, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(MODEL_DIR, f)
        if not os.path.exists(p):
            urllib.request.urlretrieve(BASE + f, p)
    return [os.path.join(MODEL_DIR, f) for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin")]


def trim(x, sr, thr=0.01):
    idx = np.where(np.abs(x) > thr)[0]
    return x if len(idx) == 0 else x[max(0, idx[0] - int(.02 * sr)): idx[-1] + int(.06 * sr)]


def split_captions(x, sr, caps):
    """Caption boundaries: char-proportional guess snapped to the quietest 40 ms nearby."""
    n = len(x) / sr
    win = int(.04 * sr)
    env = np.convolve(np.abs(x), np.ones(win) / win, mode="same")
    weights = np.array([len(c) for c in caps], float)
    cuts, acc = [0.0], 0.0
    for w in weights[:-1]:
        acc += w / weights.sum() * n
        lo, hi = int(max(0, acc - .35) * sr), int(min(n, acc + .35) * sr)
        cuts.append((lo + int(np.argmin(env[lo:hi]))) / sr if hi > lo else acc)
    cuts.append(n)
    return [(cuts[i], cuts[i + 1]) for i in range(len(caps))]


def main(script_path, out):
    spec = json.load(open(script_path))
    k = Kokoro(*ensure_models())
    sr, chunks, t = 24000, [], 0.0
    timing = {"scenes": []}
    chunks.append(np.zeros(int(LEAD * sr))); t += LEAD
    for si, sc in enumerate(spec["scenes"]):
        scene = {"id": sc["id"], "start": t, "captions": []}
        for j, sen in enumerate(sc["sentences"]):
            a, sr = k.create(sen["say"], voice=spec.get("voice", "bm_george"),
                             speed=spec.get("speed", 1.0), lang="en-gb" if spec.get("voice", "").startswith("b") else "en-us")
            a = trim(a, sr)
            for (s, e), c in zip(split_captions(a, sr, sen["captions"]), sen["captions"]):
                scene["captions"].append({"text": c, "start": round(t + s, 3), "end": round(t + e, 3)})
            chunks.append(a); t += len(a) / sr
            last = j == len(sc["sentences"]) - 1
            gap = (TAIL if si == len(spec["scenes"]) - 1 else GAP_SCENE) if last else GAP_SENT
            chunks.append(np.zeros(int(gap * sr))); t += gap
        scene["end"] = t
        timing["scenes"].append(scene)
    timing["duration"] = t
    os.makedirs(out, exist_ok=True)
    sf.write(os.path.join(out, "voice.wav"), np.concatenate(chunks).astype(np.float32), sr)
    json.dump(timing, open(os.path.join(out, "timing.json"), "w"), indent=1)
    print(f"voice {t:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:3])
