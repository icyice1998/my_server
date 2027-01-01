---
name: toon-story
description: Make a wordless emotional 2D cartoon short (thick ink outlines, painted backgrounds, name tags over characters, film grain, music-driven cuts) in 9:16, drawn and scored entirely in code. Use for /toon-story or "animated story like My Grandpa's Life" requests.
---

# Wordless cartoon story

No AI credits, stock art or samples: Canvas 2D for the picture, Node for the music.
Needs Node 20+, ffmpeg and Playwright with Chromium.

```bash
cd .claude/skills/toon-story/scripts
OUT=/path/to/output            # create it first; keep renders out of git
node music-kept-going.mjs $OUT/music.wav
node render.mjs --out $OUT --stills 2.8,7.8,14.9,23.2,31.9,41.3   # check first
node render.mjs --out $OUT     # $OUT/kept-going.mp4, 1080x1920, 24 fps, about a minute
```

| File | Holds |
|---|---|
| `toon.js` | `person` (man, child, front or back), `shadow` monsters, `tag`, backgrounds `BG`, effects, film finish |
| `story-kept-going.js` | Scene list `[start, end, draw]`, poses, title, closing caption |
| `music-kept-going.mjs` | Chords, melody and sound effects, at 80 bpm (one bar = 3 s) |

## "Old object" stories (faceless round-headed characters)

| Story | Files | Look |
|---|---|---|
| Just an Old Axe, 40 s | `story-old-axe.js`, `music-old-axe.mjs` | Name tags, big captions, action flashback |
| Who Cut the Rope?, 44 s | `story-cut-rope.js`, `music-cut-rope.mjs` | Speech bubbles, cold and warm light, quiet twist |

Render with `--story old-axe` or `--story cut-rope`, using that story's music script.
`doll.js` holds the characters (`doll`), props, captions (`sub`, `bubble`) and sets;
`synth.mjs` holds the instruments, effects and mastering shared by both scores.

Structure: a child finds a damaged object and asks about it, flashback, the damage is
explained at the climax, back to the present, and one last line changes its meaning.
Show the finished picture on frame 0 (no fade-in), since it becomes the thumbnail.

## Make a new story

1. Write the plot as 3-second beats: problem, try, fail, get up, lowest point,
   reason to go on, biggest effort, reward, last twist.
2. Copy both `*-kept-going` files to a new name; render with `--story NAME`.
3. Edit the scene list. Poses are plain objects; `blend(a, b, k)` animates between them.
   `hands` are relative to the shoulders, `feet` to the ground; `s: 3.1` turns a person into a close-up.
4. Move the sound effects to match the new hit times.

## Rules

- Tell it without dialogue. Name tags carry the meaning: a problem gets a name, and
  the same man can change from "Him" to "Dad".
- Cut on the bar line. Go silent at the lowest point.
- Give the hero one bright object (the red scarf) and explain it halfway through.
- Cold colours for the struggle, warm for the reason, sunrise for the end.
- Original characters only. Never copy a reference's characters, title or watermark.
- Keep every frame a pure function of time; frames render in parallel chunks.
- Keep faces clear of the title (y < 260) and of app buttons at the bottom.
