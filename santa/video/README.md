# 🎬 The Silver Lanes video

[`silver-lanes.mp4`](silver-lanes.mp4): 53 seconds, 1920 × 1080, with music.

The terminal text comes from the code. `outputs.ts` runs the text of the `.rt` files through the model on the two lists in [`../examples/`](../examples), and `render.py` types what it printed. The typing is an animation, and no running `secret_santa` was filmed. The three numbers near the end are those in [the README](../README.md).

The tune is the chorus of "Jingle Bells" (James Pierpont, 1857, public domain), and `music.py` makes the sound from scratch. The pictures are drawn by `render.py`, so nothing here is anyone else's.

## 💼 For LinkedIn

| File | What it is |
|---|---|
| [`silver-lanes-linkedin.mp4`](silver-lanes-linkedin.mp4) | The same scenes laid out again for a phone: 41 seconds, 1080 × 1350, with music. It reads without sound. |
| [`linkedin-cover.png`](linkedin-cover.png) | The cover, 1080 × 1350 |

## 🎨 To make them again

With Python 3, pycairo, Pango and ffmpeg, in about seven minutes:

```sh
cd santa/video
node outputs.ts
python3 music.py /tmp/music.wav
python3 render.py outputs.json /tmp/music.wav silver-lanes.mp4
python3 music.py /tmp/short.wav short
python3 linkedin.py outputs.json /tmp/short.wav silver-lanes-linkedin.mp4
python3 linkedin.py outputs.json --cover linkedin-cover.png
```
