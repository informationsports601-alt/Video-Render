# Video-Render — Local + AI Video Studio

A local-first toolkit for animated Reels, image motion graphics, optional Runway text-to-video, Bangla/English narration, estimated subtitle timing, stock-footage montage and FFmpeg finishing.

**Important distinction:** the built-in renderer creates motion-graphics animation; it does not generate photorealistic AI video. A hosted text-to-video model still needs a provider account/API key and may charge credits. No paid generation is silently triggered.

## Included
- Animated text and image-based videos (9:16, 16:9, 1:1).
- Bangla/English ElevenLabs voiceover (when configured), with automatic Edge TTS fallback.
- Estimated timed subtitle chunks generated from narration duration.
- Optional stock footage: Pexels/Pixabay API search/download; validated local Coverr and Mixkit clips.
- FFmpeg finishing: crop, subtitle burn-in, logo overlay, narration/music mix and 1080p/4K output.
- Existing ShohorFly sample renderers: `reel.py` and `render4k.py`.

## Install
Python 3.10+, FFmpeg and fonts are required.

```bash
python -m pip install -r requirements.txt
sudo apt-get install ffmpeg fonts-dejavu-core fonts-noto-core
```

## Quick start
```bash
# Animated text
python main.py text --text "Explore Europe with ShohorFly" --duration 8 --language en

# Animate a still image
python main.py image --image assets/photo.jpg --duration 8

# Standalone Bangla voiceover
python main.py voiceover --text "স্বপ্নের ইউরোপ ভ্রমণ" --language bn

# Full local pipeline: motion graphics + narration + estimated captions
python pipeline.py --script "ইতালি, ফ্রান্স ও সুইজারল্যান্ড ঘুরে দেখুন।" --language bn --output outputs/europe.mp4

# Add music and a logo; export 4K (upscaled from generated/source footage)
python pipeline.py --script script.txt --language bn --music assets/music.mp3 --logo assets/logo.png --resolution 4k\n\n# Use ElevenLabs explicitly (requires ELEVENLABS_API_KEY)\npython pipeline.py --script script.txt --language bn --tts-provider elevenlabs

# Pexels video search (requires PEXELS_API_KEY)
export PEXELS_API_KEY="your-key"
python pipeline.py --script script.txt --stock --stock-provider pexels

# Pixabay video search (requires PIXABAY_API_KEY)
export PIXABAY_API_KEY="your-key"
python pipeline.py --script script.txt --stock --stock-provider pixabay

# Coverr and Mixkit: download MP4s from official sites, then validate/register them
python register_stock.py --provider coverr --source-url "PASTE_CLIP_PAGE_URL"
python register_stock.py --provider mixkit --source-url "PASTE_CLIP_PAGE_URL"
python pipeline.py --script script.txt --stock --stock-provider coverr
python pipeline.py --script script.txt --stock --stock-provider mixkit

# Disable narration/captions
python pipeline.py --script "A cinematic journey begins." --no-voice --no-captions
```

## Stock footage

- **Pexels:** set `PEXELS_API_KEY`; searches and downloads videos using the Pexels API.
- **Pixabay:** set `PIXABAY_API_KEY`; searches and downloads videos using the Pixabay API.
- **Coverr / Mixkit:** this project does not scrape these sites or claim an unofficial API. Download MP4s from their official pages, review each clip's license, then run `register_stock.py --provider coverr|mixkit --source-url "clip page URL"`. The tool validates MP4 video streams with ffprobe and writes a source manifest.
- **local:** combines MP4 files from the Coverr and Mixkit folders, including nested folders.

Example: `python pipeline.py --script script.txt --stock --stock-provider pixabay`. Review selected footage and license terms before commercial use. If stock retrieval fails, the pipeline falls back to animated graphics.

## Audio and caption notes
Narration uses ElevenLabs when ELEVENLABS_API_KEY is configured and --tts-provider auto (default); otherwise it falls back to Edge TTS. ElevenLabs requests use the multilingual v2 model and return word/character alignment for subtitle timing. Explicit --tts-provider elevenlabs fails clearly if the key is missing. Captions use Edge TTS word-boundary events to align subtitle chunks to the generated narration (boundary quality can vary; this is not a separate forced-alignment model). When narration and music are both present, FFmpeg sidechain compression ducks music under speech.

## 4K note
The editor can export 2160x3840 (vertical) or 3840x2160 (landscape) by upscaling. This increases pixel dimensions but does not create native 4K source detail.

## Optional real AI video (Runway Dev)
The repository includes an optional Runway Dev adapter. Set `RUNWAYML_API_SECRET` from your Runway Dev account, then run:

```bash
python pipeline.py --script script.txt --ai-video --ai-model seedance2_5 --ai-duration 5

# Multi-scene storyboard: one separately billed AI generation per scene
python pipeline.py --script script.txt --ai-scenes --max-scenes 4 --ai-duration 5
```

This submits billable AI generations; it is never called unless `--ai-video` or `--ai-scenes` is explicitly supplied. Multi-scene mode creates one clip for each sentence/scene (up to `--max-scenes`) and joins them in order. It does not guarantee identical characters across shots without reference-image conditioning. Check your Runway workspace model access and current credit cost before running. Keep the key in an environment variable or GitHub Actions secret; never commit it. Both modes add narration/captions/music/logo through the local editor. The Runway adapter currently supports portrait and landscape, not square output.

## Automated tests\n\nRun `pip install -r requirements-dev.txt` then `pytest -q`. GitHub Actions compiles the modules, runs unit tests and renders a one-second smoke-test MP4.\n\n## Outputs
Rendered MP4, narration MP3 and subtitle files are written locally under `outputs/`; they are not committed to GitHub automatically.
\n\n## ElevenLabs setup\n\nAdd the secret `ELEVENLABS_API_KEY` under GitHub repository Settings → Secrets and variables → Actions → New repository secret. Never commit the key or paste it into source files. Optional voice overrides: `ELEVENLABS_VOICE_ID_BN` and `ELEVENLABS_VOICE_ID_EN`. Defaults are a warm Bangla male narrator (Shimul) and an energetic English social-media narrator (Liam). ElevenLabs usage consumes account credits according to your plan; the code does not bypass plan limits.\n

## Claude Code setup

See [CLAUDE.md](CLAUDE.md) for repository-specific agent instructions and [STOCK_FOOTAGE_WORKFLOW.md](STOCK_FOOTAGE_WORKFLOW.md) for enabling cloud network access, configuring Pexels/Pixabay API secrets, and running the stock-footage-to-Reel workflow in Claude Code. Cloud network permissions must be configured in Claude's environment; repository files cannot grant internet access.


## Automatic stock-provider fallback

Run `python pipeline.py --script script.txt --stock --stock-provider auto` to try Pexels, Pixabay, local Coverr clips, local Mixkit clips, other local MP4s, and direct MP4 URLs in `STOCK_VIDEO_URLS`. Providers that lack keys, network access, or clips are skipped. If no footage source is available, the existing animated-graphics fallback remains unchanged.

For direct MP4 URLs (only use clips you are authorized to download):
```bash
export STOCK_VIDEO_URLS="https://example.com/clip-one.mp4,https://example.com/clip-two.mp4"
python pipeline.py --script script.txt --stock --stock-provider auto --resolution 1080p
```

Coverr and Mixkit continue to use clips downloaded manually from their official pages and placed in `assets/stock/coverr/` and `assets/stock/mixkit/`. This project does not scrape those sites or bypass their terms. Existing provider-specific commands remain supported.
