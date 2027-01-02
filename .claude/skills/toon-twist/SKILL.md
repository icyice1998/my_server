---
name: toon-twist
description: Make a 44 s cartoon short about an old damaged object with a quiet twist about who really did it, told through speech bubbles, a cold flashback between two rivals and a warm reunion (faceless round-headed characters, 9:16, code-drawn with synthesized music). Use for /toon-twist or "helmet in the snow / who shot you" style requests.
---

# Quiet twist cartoon

Example: "Who Cut the Rope?", 44 s. The question in the first five seconds gets an unexpected answer.
No AI credits, stock art or samples. Needs Node 20+, ffmpeg and Playwright with Chromium.

## Make the video

The code is shared with `/toon-story` and lives in its folder.

```bash
cd .claude/skills/toon-story/scripts
OUT=/path/to/output            # create it first; keep renders out of git
node music-cut-rope.mjs $OUT/music.wav
node render.mjs --out $OUT --story cut-rope --stills 1.2,3.8,9.6,15.6,18,23.3,26.2,33.2,37.8,42.8   # check first
node render.mjs --out $OUT --story cut-rope     # $OUT/cut-rope.mp4, 1080x1920, 24 fps
ffmpeg -i $OUT/cut-rope.mp4 -c:v libx264 -crf 24 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -c:a copy -movflags +faststart $OUT/who_cut_the_rope.mp4   # about 20 MB
```

| File | Holds |
|---|---|
| `story-cut-rope.js` | Scene list `[start, end, draw]`, poses, captions |
| `music-cut-rope.mjs` | Score and sound effects for this story |
| `doll.js` | Characters (`doll`), props, captions (`sub`, `bubble`), sets |
| `synth.mjs` | Instruments, effects, mastering |
| `toon.js` | Drawing basics, camera, film finish |

## Story structure

| Time | Beat |
|---|---|
| 0-5 | Close-up of the object; the kid asks "who did this?" |
| 6-7.6 | The worst moment, without explanation |
| 7.6-14 | "The day before": the two are rivals |
| 14-21 | One saves the other; a promise by warm light |
| 21-29 | The worst moment again, now explained: the twist |
| 29-34 | The promise is kept |
| 34-41 | Today: the answer, a knock, the old rival |
| 41-44 | Both halves of the object together again |

## Make a new story

1. Choose the object, the damage on it, and the last line that changes its meaning. Write those first.
2. Copy `story-cut-rope.js` and `music-cut-rope.mjs` to a new name; render with `--story NAME`.
3. Edit the scene list, then move the sound effects to the new hit times.
4. Add new props and sets to `doll.js`; do not change existing ones, other stories use them.

## Rules

- The kid's question must make the viewer guess wrong.
- Say the key line twice: once as a promise, once when it is kept.
- At most five words in a bubble, one bubble at a time, never over a face.
- Cold blue for danger, one warm light for friendship. Go silent just before the twist.
- Show the finished picture on frame 0 (no fade-in); it becomes the thumbnail.
- Original characters and stories only. Never copy a reference's art, title or account name.
- Keep every frame a pure function of time; frames render in parallel chunks.
- Before delivering: check a contact sheet, confirm duration and audio with `ffprobe`, and mention any flashes.
