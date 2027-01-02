---
name: toon-action
description: Make a 40 s cartoon short where a kid asks Grandpa about a damaged old object and the answer is an explosive action flashback, ending on one emotional line (faceless round-headed characters, name tags, big captions, 9:16, code-drawn with synthesized music). Use for /toon-action or "grandpa war story / old knife" style requests.
---

# Action flashback cartoon

Example: "Just an Old Axe", 40 s. A calm room, a violent memory, a calm room again.
No AI credits, stock art or samples. Needs Node 20+, ffmpeg and Playwright with Chromium.

## Make the video

The code is shared with `/toon-story` and lives in its folder.

```bash
cd .claude/skills/toon-story/scripts
OUT=/path/to/output            # create it first; keep renders out of git
node music-old-axe.mjs $OUT/music.wav
node render.mjs --out $OUT --story old-axe --stills 1.8,5.6,8,11.9,17.4,20,25.3,38.8   # check first
node render.mjs --out $OUT --story old-axe     # $OUT/old-axe.mp4, 1080x1920, 24 fps
ffmpeg -i $OUT/old-axe.mp4 -c:v libx264 -crf 24 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -c:a copy -movflags +faststart $OUT/just_an_old_axe.mp4   # about 20 MB
```

| File | Holds |
|---|---|
| `story-old-axe.js` | Scene list `[start, end, draw]`, poses, captions |
| `music-old-axe.mjs` | Score and sound effects for this story |
| `doll.js` | Characters (`doll`), props, captions (`sub`, `bubble`), sets |
| `synth.mjs` | Instruments, effects, mastering |
| `toon.js` | Drawing basics, camera, film finish |

Second example: "Just an Old Scope", 43 s, a duel between two snipers (`--story old-scope`,
`music-old-scope.mjs`). Reuse from it: `rifle`, `scope`, `padlock`, `ribbon` and the `ruins` and `nest`
sets in `doll.js`; the `lens` (view through a scope) and split-screen shots in `story-old-scope.js`;
`shot`, `bolt` and `hush` (ticking tension) in the music file.

## Story structure

| Time | Beat |
|---|---|
| 0-5 | Cosy room; the kid asks about the damage |
| 5-6.6 | Push in on the object, flash to the past |
| 6.6-15 | Three fast action shots, each under 2.5 s |
| 15-18 | One quiet shot: who he is saving |
| 18-27 | Biggest danger; the damage happens here; escape |
| 27-30 | What it cost |
| 30-33 | Today: "It's nothing." |
| 33-40 | Someone carries proof from the flashback; last line |

## Make a new story

1. Choose the object, the damage on it, and the last line that changes its meaning. Write those first.
2. Copy `story-old-axe.js` and `music-old-axe.mjs` to a new name; render with `--story NAME`.
3. Edit the scene list, then move the sound effects to the new hit times.
4. Add new props and sets to `doll.js`; do not change existing ones, other stories use them.

## Rules

- Grandpa always understates it. The viewer knows more than the kid does.
- Plant one small prop in the flashback (the teddy bear) that returns at the end.
- Blue and purple for the room, orange for the flashback.
- Show danger through impact, shake and sound, without blood.
- Show the finished picture on frame 0 (no fade-in); it becomes the thumbnail.
- Original characters and stories only. Never copy a reference's art, title or account name.
- Keep every frame a pure function of time; frames render in parallel chunks.
- Before delivering: check a contact sheet, confirm duration and audio with `ffprobe`, and mention any flashes.
