# Video-Render

A Python toolkit for generating and editing short videos in Bangla and English.

## Features

- Text to video
- Image to video
- Script to reel
- Bangla and English neural voice generation
- Trim and merge
- Background music
- Bangla/English subtitles
- Transitions and filters
- Logo and watermark
- Export in `9:16`, `16:9`, or `1:1`
- Flask web interface

## Installation

Install FFmpeg first, then the Python dependencies:

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg
pip install -r requirements.txt
```

## CLI

```bash
python main.py text --text "স্বাগতম" --output output.mp4
python main.py image --image photo.jpg --duration 10 --output output.mp4
python main.py script --script script.txt --output reel.mp4 --size 9:16
python main.py edit --input input.mp4 --output final.mp4 --start 0 --end 15 --music bg.mp3 --size 9:16
```

### Generate a voiceover

The `voiceover` command uses Microsoft Edge neural TTS via `edge-tts`.
An internet connection is required while generating the MP3.

```bash
python main.py voiceover --text "আপনার ভ্রমণ শুরু হোক আজই" --language bn --output outputs/voiceover.mp3
python main.py voiceover --text "Discover Europe with ShohorFly" --language en --output outputs/voiceover-en.mp3
```

Default voices:
- Bangla: `bn-BD-NabanitaNeural`
- English: `en-US-AriaNeural`

Override the voice with `--voice VOICE_NAME`; adjust delivery with `--rate +5%` or `--volume +0%`.

## Python example

```python
from editor import VideoEditor
from tts import generate_voiceover

voice_path = generate_voiceover(
    "আপনার ভ্রমণ শুরু হোক আজই",
    output="outputs/voiceover.mp3",
    language="bn",
)

editor = VideoEditor("input.mp4")
editor.trim(start=0, end=15)
editor.add_music("bg_music.mp3")
editor.add_subtitle("Bangla + English")
editor.add_logo("logo.png")
editor.add_transition("zoom")
editor.export("final_reel.mp4", size="9:16")
```

## Web interface

```bash
python app.py
```

Open `http://localhost:5000`.

## Render from a GitHub issue

Once the GitHub Actions workflow is available on the default branch, put the script
in an issue body and optionally add settings on separate lines:

```text
language: bn
size: 9:16
duration: 10

এখানে আপনার ভিডিওর স্ক্রিপ্ট লিখুন।
```

Comment `/render` on the issue. The workflow posts a link to the run, where the
MP4 artifact can be downloaded for 7 days.

## ShohorFly stock-footage Reel workflow

The issue-comment renderer uses:
- Pexels stock-video search/download for each scene.
- Microsoft Edge neural Bengali (Bangladesh) female voice: `bn-BD-NabanitaNeural`.
- Bengali text overlays with Noto Sans Bengali and FFmpeg.
- Vertical 9:16 output by default.

Stock footage is searched from Wikimedia Commons using its public API; no API key is required.
Individual media files may have attribution or license requirements; review the selected
file metadata before external commercial publication.
