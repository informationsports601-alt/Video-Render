# Video-Render — Local Video Studio

A local-first toolkit for animated Reels, image motion graphics, Bangla/English narration, subtitle timing, Pexels stock-footage montage and FFmpeg finishing.

**Important distinction:** the built-in renderer creates motion-graphics animation; it does not generate photorealistic AI video. A hosted text-to-video model still needs a provider account/API key and may charge credits. No paid generation is silently triggered.

## Included
- Animated text and image-based videos (9:16, 16:9, 1:1).
- Bangla/English Edge TTS voiceover.
- Estimated timed subtitle chunks generated from narration duration.
- Optional Pexels clip search, download and ordered montage (requires free Pexels API key).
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
python pipeline.py --script script.txt --language bn --music assets/music.mp3 --logo assets/logo.png --resolution 4k

# Try Pexels stock montage (requires PEXELS_API_KEY)
export PEXELS_API_KEY="your-key"
python pipeline.py --script script.txt --stock --music assets/music.mp3

# Disable narration/captions
python pipeline.py --script "A cinematic journey begins." --no-voice --no-captions
```

## Stock footage
Set `PEXELS_API_KEY` in the environment. The montage searches for clips using each script sentence, downloads and assembles an ordered montage. Search results may not perfectly match the meaning; review clips and follow Pexels' license/API terms before commercial use.

## Audio and caption notes
Narration is generated using Edge TTS and needs an internet connection. Subtitle chunks are estimated proportionally from narration duration; they are not phoneme-accurate or word-level forced alignment. Background music is mixed at a lower volume under the narration, but advanced sidechain ducking is not implemented.

## 4K note
The editor can export 2160x3840 (vertical) or 3840x2160 (landscape) by upscaling. This increases pixel dimensions but does not create native 4K source detail.

## True generative AI video
Photorealistic text-to-video is not included in the no-key local renderer. It requires a chosen provider, API credentials and available credits. Keep credentials in environment variables or GitHub Actions secrets; never commit keys. Provider usage and prices must be checked before enabling generation.

## Outputs
Rendered MP4, narration MP3 and subtitle files are written locally under `outputs/`; they are not committed to GitHub automatically.
