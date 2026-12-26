# Video Render Studio

A configurable vertical-video renderer that prefers real stock footage and automatically falls back to animated motion graphics when footage is unavailable.

## Features
- Pixabay first, then Pexels (optional API key); safe animated graphics fallback if no clips are found.
- Bangla and English captions with Noto font discovery, text wrapping, outlines and animation styles (fade, slide, pop, typewriter, wipe, bounce, zoom, glitch).
- Selectable colour palettes (ocean, sunset, emerald, sand, violet, mono), animated grain/grid/scanline/bokeh textures and per-scene palette overrides.
- Scene text fades out cleanly at scene boundaries; zoom and glitch motion presets add visual variation.
- Optional Bangla/English voiceover through Edge TTS; local eSpeak fallback where installed.
- Original background music and generated whoosh, hit, riser and click SFX. No copyrighted track is bundled.
- FFmpeg H.264/AAC output, 9:16 by default, configurable duration/FPS/resolution.
- 4K export helper upscales the finished master to 2160x3840.

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Install FFmpeg on your OS and ensure ffmpeg + ffprobe are on PATH.
cp .env.example .env
# Add PIXABAY_API_KEY (recommended) and/or PEXELS_API_KEY to .env.
python reel.py --config example.json
python render4k.py output/reel.mp4 output/reel_4k.mp4
```

On Windows use `.venv\\Scripts\\activate`. API keys are read from environment variables; never commit real keys.

## Configure
Edit `example.json`: title, language, duration, stock search queries, scene text, animation, voice, music and output. Use `language: "both"` to render Bangla and English lines together. For a custom job, copy the example and pass its path to `--config`.

## Stock fallback behavior
1. Pixabay API (requires `PIXABAY_API_KEY`).
2. Pexels API (requires `PEXELS_API_KEY`).
3. Generated animated gradient / particles / geometric shapes. Rendering continues even when the network or APIs are unavailable.

Mixkit and Coverr do not provide a general-purpose public search API suitable for unattended downloading; this renderer does not scrape them. Add licensed local clips in `assets/stock/` and set `local_stock_dir` in the config to use them.

## Voice
Edge TTS is optional (`pip install edge-tts`) and needs internet. If unavailable, the renderer tries `espeak-ng`/ `espeak`; otherwise it creates a silent voice track and logs a clear warning. Voice text is taken only from the supplied scene copy; no facts or dialogue are invented.

## Output
MP4s are written to `output/` and are not committed to Git. Check the license and usage terms for every downloaded stock clip before publishing.


## Visual direction presets
Set top-level `palette` to `ocean`, `sunset`, `emerald`, `sand`, `violet` or `mono`.
Set top-level `texture` to `grain`, `grid`, `scanlines` or `bokeh`. A scene can override the accent palette with its own `palette`. Supported text animations include `fade`, `slide`, `pop`, `bounce`, `typewriter`, `wipe`, `zoom` and `glitch`.
