# Video-Render — Animated & AI-assisted Video Studio

A local-first toolkit for animated Reels, image motion graphics, Bangla/English voiceover, FFmpeg editing, optional stock-footage downloads, and the ShohorFly procedural Europe-tour sample.

**AI-video distinction:** The built-in generator creates animated motion-graphics videos locally. It is not a photorealistic generative text-to-video model. A hosted generative video provider needs its own API credentials and may consume paid credits.

## Features
- Text-to-video with animated gradients, animated title entrance and progress animation.
- Image-to-video with subtle motion, animated light sweep and title treatment.
- Script-to-reel generation.
- Bangla and English neural voiceover through Edge TTS (internet required).
- Optional Pexels stock video search/download using a free API key.
- FFmpeg editing: trim, music, subtitles, aspect-ratio conversion and H.264 export.
- Existing ShohorFly reel.py and render4k.py renderers remain available. The current 4K script upscales 1080p frames; it is not native-detail 4K.

## Install
Python 3.10+, FFmpeg and fonts are required.

    python -m pip install -r requirements.txt
    sudo apt-get install ffmpeg fonts-dejavu-core

## Quick start
    # Animated text video — no paid API
    python main.py text --text "Explore Europe with ShohorFly" --duration 8 --language en

    # Animate a still image
    python main.py image --image assets/photo.jpg --duration 8

    # Script-to-reel with Bangla voiceover (network required for TTS)
    python main.py script --script "ইউরোপ ভ্রমণের দারুণ সুযোগ। আজই বুক করুন।" --language bn

    # One-command animated reel pipeline
    python pipeline.py --script "ইতালি, ফ্রান্স ও সুইজারল্যান্ড ঘুরে দেখুন।" --language bn --output outputs/europe.mp4

    # Render without voiceover
    python pipeline.py --script "A cinematic journey begins." --no-voice

    # Standalone voiceover
    python main.py voiceover --text "স্বপ্নের ইউরোপ ভ্রমণ" --language bn

    # Edit an existing video
    python main.py edit --input input.mp4 --music music.mp3 --subtitle captions.srt --output outputs/edited.mp4

    # Optional Pexels stock footage
    python -c "from stock_footage import download_stock; print(download_stock('Swiss Alps travel'))"

    # Existing ShohorFly motion-graphics sample
    python reel.py audio
    python reel.py seg 0 900 outputs/shohorfly_1080.mp4
    python render4k.py 0 900 outputs/shohorfly_4k.mp4

## Stock footage
Set the PEXELS_API_KEY environment variable before using stock_footage.download_stock. Downloads are cached under assets/stock. Follow Pexels' current license and API terms; confirm commercial-use and attribution requirements for each asset.

## Hosted AI video providers
This repository does not pretend a hosted AI video service is available without credentials. A provider adapter must implement authenticated job creation, polling, download and error handling. Keep keys in environment variables; never commit API keys. Free tiers and credit limits depend on the provider.

## Known limitations
- Stock-footage helper downloads clips but does not yet automatically choose and assemble a full scene-by-scene stock montage.
- Edge TTS needs internet access at generation time; upstream voice availability can change.
- Voiceover is currently muxed as narration; advanced word-level forced alignment and automatic music ducking are not yet implemented.
- 4K output is upscaled from 1080p, not native-detail 4K.
- MP4 outputs are generated locally and are not committed to GitHub.

## Troubleshooting
- Check ffmpeg -version.
- If TTS/network is unavailable, use --no-voice.
- If Pexels returns an authorization/quota error, check the API key and quota.
- Use the outputs/ directory for generated files.
