# Video-Render

A Python toolkit for generating and editing short videos in Bangla and English.

## Features

- Text to video
- Image to video
- Script to reel
- Bangla and English voice generation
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

## Python example

```python
from editor import VideoEditor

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

### Required GitHub Actions secret

Create a Stock footage is searched from Wikimedia Commons using its public API; no API key is required. Individual media files may have attribution or license requirements; review the selected file metadata before external commercial publication.



## Complete Video Studio (new)

The new mobile-friendly production dashboard is available at `/studio` when the Flask app is running:

```bash
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000/studio` (or the equivalent address of your hosted app).

### Included workflow

1. Choose **Cinematic story** or **ShohorFly travel ad**.
2. Enter a brief, duration, language, aspect ratio, and any verified package facts.
3. Generate an editable storyboard and scene prompts.
4. Upload your own/generated clips, images, voiceovers, music, and SFX.
5. Paste the uploaded asset paths into the timeline JSON and add overlay copy.
6. Render the MP4 using FFmpeg.

The dashboard API is mounted under `/studio/api`. Project uploads are stored under `uploads/studio`; finished videos are stored under `outputs/studio`.

### AI capability boundary

The Director currently creates structured storyboards and production-ready prompts using deterministic templates. It is **not yet connected to a generative language model**, and it does not generate video footage itself. To create new moving scenes, connect a video-generation provider or supply footage. Rendering, compositing, title animation, audio mixing, and export run through FFmpeg.

### Testing

```bash
python -m unittest discover -s tests -v
```

The test suite includes Director validation and an FFmpeg render smoke test (the latter is skipped when FFmpeg is unavailable).
