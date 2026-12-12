# The Hunt (15 s, 1920x1080, 30 fps)

A bacterium slips into the bloodstream, leaking a chemical trail that the flow carries away.
The trail wakes a neutrophil, which crawls upstream against the current, wraps the fleeing
bacterium in two pseudopods, swallows it into a phagosome and digests it; the trail goes dark.

Made with the `make-the-film` skill. NumPy-only renderer, synthesized stereo score on the same clock.

    python3 sound.py score.wav                     # score (needs numpy, soundfile)
    python3 film.py stills 0,3,6.4,10.8,12.6 960   # quick look
    python3 film.py render 1920 picture.mp4        # ~3 min on 4 CPU cores
    ffmpeg -i score.wav -af "volume=5dB,alimiter=limit=0.63:level=disabled" score_n.wav
    ffmpeg -i picture.mp4 -i score_n.wav -map 0:v -map 1:a -c:v libx264 -crf 22 -pix_fmt yuv420p -c:a aac -b:a 256k the-hunt.mp4

Story beats (film.py): SENSE 3.0, SQUEEZE 6.4, FLEE 7.6, GRAB 10.2, CLOSE 11.4, SWALLOW 12.4, DONE 14.0.
`workprint.mp4` is the 960 px workprint kept as the baseline.
