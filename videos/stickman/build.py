"""Render + mix a B9 whiteboard project.

python3 build.py ../tommy-gun                -> ../tommy-gun/tommy-gun.mp4
python3 build.py ../tommy-gun --stills       -> ../tommy-gun/stills.jpg contact sheet only
Needs: tts.py run first (build/voice.wav, build/timing.json); the stickman repo for audio.
"""
import importlib.util, json, os, shutil, subprocess, sys
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pen

LIB = os.environ.get("STICKMAN_REPO", "/home/user/kaomei/stickman-video-director") + \
      "/skills/directing-stickman-videos/assets/b-audio-library/"
SFX = {"select": "audio/kenney-interface/select_002.ogg", "drop": "audio/kenney-interface/drop_002.ogg",
       "tick": "audio/kenney-rpg/metalClick.ogg", "bell": "audio/kenney-impact/impactBell_heavy_004.ogg"}
SFX_DB = {"select": -14, "drop": -12, "tick": -12, "bell": -16}


def load(proj):
    timing = json.load(open(f"{proj}/build/timing.json"))
    spec = importlib.util.spec_from_file_location("scenes", f"{proj}/scenes.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    S = [pen.Scene(s["id"], s["start"], s["end"], s["captions"]) for s in timing["scenes"]]
    S[0].start = 0.0  # first canvas visible from frame 0
    mod.author(S)
    ledger = [x for s in S for x in s.schedule()]
    return timing, S, ledger, mod


def frame_at(args):
    proj, t = args
    _, S, _, _ = CACHE.setdefault(proj, load(proj))
    sc = next((s for s in S if s.start <= t < s.end), S[-1])
    cap = next((c["text"] for c in sc.captions if c["start"] <= t < c["end"] + 0.25), None)
    return pen.render_frame(sc, t - sc.start, cap).tobytes()


CACHE = {}


def main(proj, stills=False):
    proj = os.path.abspath(proj)
    timing, S, ledger, mod = load(proj)
    out = f"{proj}/build"
    json.dump({"strokes": ledger}, open(f"{out}/strokes.json", "w"), indent=0)
    if stills:
        ts = [min(s.end - 0.05, s.start + k * (s.end - s.start) / 4) for s in S for k in (1, 2, 3, 4)]
        with Pool(4) as p: frames = p.map(frame_at, [(proj, t) for t in ts])
        thumbs = [Image.frombytes("RGB", (pen.W, pen.H), f).resize((270, 480)) for f in frames]
        sheet = Image.new("RGB", (270 * 4 + 50, 480 * len(S) + 10 * len(S)), (120, 120, 120))
        for i, th in enumerate(thumbs): sheet.paste(th, (10 + (i % 4) * 280, (i // 4) * 490))
        sheet.save(f"{proj}/stills.jpg", quality=88); print("stills", f"{proj}/stills.jpg"); return
    dur = timing["duration"]
    n = int(dur * pen.FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pen.W}x{pen.H}",
                           "-r", str(pen.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                           f"{out}/picture.mp4"], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for i, fr in enumerate(p.imap(frame_at, [(proj, k / pen.FPS) for k in range(n)], chunksize=8)):
            ff.stdin.write(fr)
            if i % 150 == 0: print(f"frame {i}/{n}", flush=True)
    ff.stdin.close(); ff.wait()
    mix(proj, timing, S, mod)


def mix(proj, timing, S, mod):
    out, dur = f"{proj}/build", timing["duration"]
    cat = json.load(open(LIB + "catalog.json"))
    mpath = LIB + next(a["path"] for a in cat["assets"] if a["id"] == mod.MUSIC)
    events = [e for s in S for e in s.sfx]
    inputs = ["-i", f"{out}/voice.wav", "-stream_loop", "-1", "-i", mpath]
    for k, _ in events: inputs += ["-i", LIB + SFX[k]]
    fl = [f"[1:a]atrim=0:{dur:.2f},volume=-27dB,afade=t=in:d=1.5,afade=t=out:st={dur - 2.5:.2f}:d=2.5[m]"]
    for i, (k, t) in enumerate(events):
        ms = int(t * 1000)
        fl.append(f"[{i + 2}:a]aresample=48000,volume={SFX_DB[k]}dB,adelay={ms}|{ms}[s{i}]")
    fl.append("[0:a]aresample=48000[v]")
    fl.append("[v][m]" + "".join(f"[s{i}]" for i in range(len(events))) +
              f"amix=inputs={len(events) + 2}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(fl), "-map", "[a]",
                    "-ac", "2", f"{out}/mix.wav"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/picture.mp4", "-i", f"{out}/mix.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    f"{out}/video.mp4"], check=True)
    slug = os.path.basename(proj)
    shutil.copy(f"{out}/video.mp4", f"{proj}/{slug}.mp4")
    print("video", f"{proj}/{slug}.mp4")


if __name__ == "__main__":
    main(sys.argv[1], "--stills" in sys.argv)
