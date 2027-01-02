---
name: how-it-works
description: Make a 50-60 s narrated 3D cutaway explainer short that builds a machine or body system one problem at a time ("but then... so you need..."), with glass tanks, pipes, particles, a city plaza set and highlighted captions, in Thai or English, 9:16. Use for /how-it-works or "how does X work" 3D explainer requests.
---

# How it works: 3D cutaway explainer

Everything is made by code: Three.js for the picture, an offline voice, synthesized music. No AI credits.

## Arguments

`/how-it-works <topic> [th|en] [30|60]`

- Language: `th` if none is given. Use `en` when the input says `en`, "English" or "อังกฤษ".
  If the input asks for both, make two videos from the same scenes.
- Length: 60 s if none is given.
- Ask only when the topic is missing. Example topic in this folder: `kidney` (artificial kidney).

## 1. Research and script

Check facts in reliable sources first, and list them at the end of the reply. For medical topics
use guidelines or major journals, and say that the video is education, not treatment advice.

The script is a chain of problems. Each fix causes the next problem:

| Part | Thai pattern | English pattern |
|---|---|---|
| Hook: a surprising result | ถ้าคุณ... จะ... | If you do X, Y happens by itself |
| How it works, close up | ข้างในมี... | Inside there are... |
| Problem, then fix (5-7 times) | แต่ถ้า... เลยต้อง... | But if... so you need... |
| Ending that changes the scale | ทั้งหมดนี้... | All of this... |

- Budget: Thai about 13 characters per second, English about 2.5 words per second.
- One idea per caption. At most about 28 Thai characters or 6 English words.
- Write numbers as words in Thai (สี่ชั่วโมง); the offline voice cannot read digits.
- Write English as its own script, not a word-for-word translation.

## 2. Files for a new topic

`topic-NAME.json`: `lines` (each has an `id`, `th` and `en`), `labels` and `sfx`.
`|` starts a new caption and `*words*` are shown in yellow. Keep the same number of captions in
both languages, because the scenes follow caption numbers.
`sfx` entries are `[line id, caption number, seconds offset, sound]`, with these sounds: whoosh, fill,
bubbles, thud, clunk, burst, sparkle, rise, down, alarm, heart.

`topic-NAME.js`: one shot per line id. Copy `topic-kidney.js` and use the kit in `world.js`:
`tank`, `pipe`, `many` (particles), `cell`, `arrow`, `glass`, `plaza`, `pop`. Time everything from
`cue(line, caption)`, never from fixed seconds, so one scene file fits both languages.

## 3. Run

```bash
cd .claude/skills/how-it-works/scripts
./setup.sh                     # once per machine: about 450 MB of voices
OUT=/path/to/output            # one folder per language; keep it out of git
voices/venv/bin/python voice.py --topic kidney --lang th --out $OUT
node sound.mjs --out $OUT
node render.mjs --out $OUT --stills 0,6,14,27,38,53   # look at these first
node render.mjs --out $OUT     # $OUT/kidney-th.mp4, 1080x1920, 24 fps
```

`voice.py` prints how much of each Thai line a speech recogniser understood. Rewrite any line
under 85%. Change length with `--speed` (default 1.12 Thai, 1.05 English).

## Voices

| Voice | Licence |
|---|---|
| Thai: Meta MMS | CC BY-NC 4.0: not for paid or monetised videos |
| English: Kokoro | Apache 2.0: commercial use is fine |
| Your own, or any other service | `--own DIR`, one file per line named `<id>.wav` |

For a monetised Thai video use `--own` with a recording or a licensed voice.

## Rules for the look

- One slow camera move per line. Cut only when the line changes.
- Keep the subject above the caption (upper 70% of the frame) and labels off the captions.
- Colour has one meaning in the whole video: here red is blood, blue is fluid, yellow is waste.
- Show the problem happening before the fix arrives.
- Frame 0 must already show the subject; it becomes the thumbnail.
- Keep every frame a pure function of time; frames render in parallel chunks.
- Original models only. Never copy a reference's models, script or watermark.

## Before delivering

Look at stills from every line in each language, confirm length and audio with `ffprobe`,
check about -14 LUFS, and tell the user which voice licence applies.
