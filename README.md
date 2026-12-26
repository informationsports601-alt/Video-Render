# Video Render Studio

A configurable vertical-video renderer that prefers real stock footage and automatically falls back to animated motion graphics when footage is unavailable.

## Features
- Coverr stock footage (API key) first, then Pixabay (API key), optional licensed local clips; safe animated graphics fallback if no clips are found.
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
# Add COVERR_API_KEY and/or PIXABAY_API_KEY to .env.
python reel.py --config example.json
python render4k.py output/reel.mp4 output/reel_4k.mp4
```

On Windows use `.venv\\Scripts\\activate`. API keys are read from environment variables; never commit real keys.

## Configure
Edit `example.json`: title, language, duration, stock search queries, scene text, animation, voice, music and output. Use `language: "both"` to render Bangla and English lines together. For a custom job, copy the example and pass its path to `--config`.

## Stock fallback behavior
1. Coverr API (requires `COVERR_API_KEY`); vertical free clips are preferred, with a broader free-clip search fallback. Free Demo tier allows 50 API requests/hour and requires an app-level visible “Videos by Coverr” credit link.
2. Pixabay API (requires `PIXABAY_API_KEY`) if Coverr has no usable clip.
3. Optional licensed local clips from `assets/stock/` (or the configured `local_stock_dir`).
4. Generated animated gradient / particles / geometric shapes. Rendering continues when no source returns a usable clip.

Mixkit has no supported public search API for this renderer; manually download clips whose license permits your intended use and place them in `assets/stock/`. The renderer does not scrape Mixkit.

## Voice
- Bangla narration uses Microsoft Edge neural voices via the free `edge-tts` Python package (no API key; internet required): `bn-BD-NabanitaNeural` or `bn-BD-PradeepNeural`.
- English narration uses `en-US-JennyNeural` or `en-US-GuyNeural`.
- With `language: "both"`, Bangla and English are synthesized separately with language-appropriate voices and placed sequentially within each scene; they are not read together by one Bangla voice.
- The renderer validates each generated audio file and the final voice mix. If Edge TTS is unavailable, it tries a locally installed eSpeak voice; if no usable voice exists, it logs a warning and renders without narration rather than pretending a voice track exists.
- Voice text is taken only from `voice_bn` / `voice_en` or the supplied scene copy; no facts or dialogue are invented.
- Example: set `"language": "bn"` for Bangla-only narration, or `"both"` for Bangla plus English.

## Output
MP4s are written to `output/` and are not committed to Git. Check the license and usage terms for every downloaded stock clip before publishing.


## Unlimited custom visual system
There is no fixed preset-count limit. Presets are starting points; create new looks directly in JSON.

### Custom colours
`palette` accepts a preset name, one HEX colour, an RGB triplet, a three-colour array (top/bottom/glow), or an object:
```json
"palette": {"top":"#08152B","bottom":"#173F68","glow":"#FFB86B"}
```
Use any valid HEX/RGB colours. A scene may override the global palette.

### Mix procedural textures
`texture` accepts one layer, a comma/plus-separated string, a list of layers, or an object with unlimited layer combinations and tunable values:
```json
"texture": {
  "layers":["grain","bokeh","rings","waves","grid","vignette"],
  "density":72, "opacity":95, "speed":1.4, "scale":1.3,
  "grain_amount":4, "grid_spacing":64, "line_opacity":24,
  "ring_count":5, "ring_speed":90, "wave_count":7
}
```
Available procedural layer engines include grain/noise, grid/mesh, scanlines/lines, bokeh/particles/dots/stars, rings/ripples, waves, vignette and glow/aurora. Combine layers and tune density, speed, scale, spacing and opacity.

### Custom text motion
Keep using the built-in animation names, or use a parameterized object for custom timing and motion:
```json
"animation": {
  "type":"custom", "entrance":"slide-up",
  "duration":0.9, "delay":0.1, "exit_duration":0.5,
  "distance":220, "zoom_distance":90
}
```
Use `entrance` values such as `fade`, `slide-up`, `drop`, `zoom`, `slide-left` and `slide-right`; tune duration, delay, distance and exit timing per scene. This makes combinations and variations data-driven instead of restricting creators to a short preset menu.


## Using Claude with this repository

This repository includes `CLAUDE.md` with project-specific instructions for Claude Code. It explains the existing render pipeline, stock-source rules, Bangla/English voiceover behavior, quality checks and Git safety.

### Connect Claude
1. In Claude, connect the GitHub integration and grant access to `informationsports601-alt/Video-Render`.
2. Open the repository in Claude Code (or clone it into the Claude Code workspace).
3. Ask Claude to read `CLAUDE.md` before making changes.
4. For direct GitHub edits, ensure Claude's GitHub connection has write access. Review the diff and test report before merging.

Claude connection is configured in Claude's own account/workspace; this repository does not contain personal access tokens or private credentials. The current renderer already supports optional Edge TTS for Bangla/English; install `edge-tts` and provide internet access in the render environment to use it. A connected GitHub repository alone does not provide a video-rendering machine or network access to stock providers.
