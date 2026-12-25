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

Create a Pexels API key in your Pexels account, then add it to this repository:
**Settings → Secrets and variables → Actions → New repository secret**
- Name: `PEXELS_API_KEY`
- Value: your Pexels API key

Never paste the key into an issue or commit it into the repository. If the secret is missing, the render intentionally fails with a clear error instead of creating a fake text-card video.

### Scene format

Add a `Footage:` line to each timed scene to guide stock-video search:

```text
language: bn
size: 9:16
duration: 15

0–3 sec | Hook
Voiceover: “স্বপ্নের ছুটি কাটাতে চান থাইল্যান্ডে?”
Overlay: YOUR DREAM THAILAND TRIP!
Footage: Thailand tropical beach aerial sunrise

3–6 sec | Destination
Voiceover: “দেখে নিন ব্যাংককের ঝলমলে শহর আর ফুকেটের নীল সমুদ্র।”
Overlay: BANGKOK • PHUKET
Footage: Bangkok skyline and Phuket turquoise sea

6–10 sec | Experience
Voiceover: “অসাধারণ ভ্রমণ অভিজ্ঞতা, সুন্দর মুহূর্ত আর স্মরণীয় স্মৃতি।”
Overlay: EXPLORE • RELAX • ENJOY
Footage: Thailand island longtail boat resort aerial

10–15 sec | CTA
Voiceover: “আপনার পরবর্তী ভ্রমণের সঙ্গী ShohorFly International। বুকিংয়ের জন্য এখনই DM করুন!”
Overlay: BOOK YOUR TRIP NOW | SHOHORFLY INTERNATIONAL | DM US TO BOOK
Footage: Phuket beach sunset resort
```
