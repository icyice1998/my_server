---
name: stickman-explain
description: Make a 30-60 s stickman whiteboard explainer short (B9 one-pen style from kaomei/stickman-video-director) for any topic, English or Thai, without the shortgen template or paid APIs. Use for /stickman_explain or "make a stickman video about X".
---

# stickman_explain

Replaces doodle_explain (no shortgen). Style rules come from the stickman repo's B9 Whiteboard guide;
rendering, voice and mix are local code in `videos/stickman/`.

## Setup (once per session)
- Clone the style + audio library: `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/kaomei/stickman-video-director /home/user/kaomei/stickman-video-director`
- `pip install kokoro-onnx soundfile Hershey-Fonts pillow numpy`; Kokoro model files auto-download from GitHub releases to `~/.cache/kokoro` (set `KOKORO_DIR` to reuse).
- Read `skills/directing-stickman-videos/references/b9-live-sketch.md` in the clone before planning.

## Arguments
`/stickman_explain <topic> [en|th] [30|60]`. Defaults: en, 30 s. Ask only if the topic is missing.

## 1. Research + script -> `videos/<slug>/script.json`
- Credible sources first; health topics use official guidance and cite them in the reply.
- Budget about 2.5 words/s at native speed; never speed up the voice to fit. Points start "One. / Two. / Three."
- Write numbers as words in `say`, digits in `captions`. Captions: one short semantic line each (<= about 26 chars at size 50); split by meaning, never shrink.
- Voice: `bm_george` (en). Thai: Kokoro has no Thai voice; ask the user for a TTS route.

## 2. Scenes -> `videos/<slug>/scenes.py`
- `author(S)` receives one `pen.Scene` per script scene. Use `s.cue(i, offset)` to start on caption i.
- `s.draw(paths, at, gid, color, speed)`, `s.write(text, x, y, size, at, align, color)`, `s.drag(gid, dx, dy, at)`; builders in `drawings.py` (stick, gun, gear, broom, arrow, clock, factory, trench, calendar, xmark, num_badge). Add new builders as plain polylines.
- Portrait 1080x1920: title/number y 250-480, main drawing y 500-1350, support y 1350-1600, caption baseline y 1735.
- B9 rules: one pen at a time, retained ink inside a scene, clean cuts, at least one meaningful drag (select -> move -> drop), red only for emphasis, original drawings only (no logos or known characters).
- `MUSIC = "<id>"` from the repo's `assets/b-audio-library/catalog.json` (default `bgm-cipher`).

## 3. Run
```
cd videos/stickman
python3 tts.py ../<slug>/script.json ../<slug>/build
python3 build.py ../<slug> --stills   # videos/<slug>/stills.jpg; fix every "pen overruns" warning and overlap
python3 build.py ../<slug>            # videos/<slug>/<slug>.mp4, mixed to -14 LUFS
python3 /home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/scripts/b9_check_stroke_schedule.py $PWD/../<slug>/build/strokes.json   # build/ is git-ignored
```
- Check sample frames (including during drags) and loudness, then send the mp4 with `music-credits.md` and sources.
