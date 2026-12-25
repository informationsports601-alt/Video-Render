# ShohorFly Europe Tour Reel Renderer

Procedural motion-graphics renderer for a 30-second vertical (9:16) Instagram Reel promoting the ShohorFly International Europe Tour Package (Italy, France, Switzerland).

## What it does

- Generates animated gradient backgrounds with light blobs, film grain, vignette, and contrast grade.
- Animates text with slide, fade, scale, and typewriter effects.
- Crossfades between scenes; cuts land on a 0.5 s beat grid (120 BPM).
- Synthesizes the audio track: kick, hi-hat, pad chords, whoosh transitions, and a price chime, with no external assets.
- Pipes raw frames into FFmpeg (libx264 + AAC).

## Files

- `reel.py`: 1080x1920 master renderer, scene definitions, and audio generator.
- `render4k.py`: renders the same frames and upscales them to 2160x3840 (4K).

## Usage

```bash
pip install numpy pillow
sudo apt install ffmpeg fonts-dejavu-core

python3 reel.py audio                    # writes audio.wav
python3 reel.py seg 0 900 master.mp4     # 1080p video only
python3 render4k.py 0 900 out_4k.mp4     # 4K video only (slow on one CPU)

ffmpeg -i out_4k.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

Long renders can be split into segments and joined with the FFmpeg concat demuxer.

## Limits

- No real footage, voiceover, or licensed music is included. Scenes use generated graphics and text only.
- 4K is an upscale of the 1080p master, not a native 4K render.
- MP4 outputs are not stored in this repo because they exceed GitHub's file size limits; publish them as Releases.

## Editing the reel

Scene text, colours, and timings are in the `s_*` functions and the `SC` list in `reel.py`. Audio chords and cut times are in `audio()`.
