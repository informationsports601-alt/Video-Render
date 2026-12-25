# Complete Video Studio — implementation plan

This repository is the production workspace for two connected workflows:

1. **Cinematic AI video workflow** — creative brief, storyboard, scene prompts, generated or user-supplied scene assets, voiceover, edit plan, and final render.
2. **ShohorFly travel-ad workflow** — evidence-checked package details, retention-first short-form script, scene-by-scene footage, Bangla/English narration, animated overlays, music/SFX, and vertical export.

## What is already present

- Flask upload/basic render page.
- FFmpeg helpers and simple text/image/script generation.
- A GitHub Actions issue-comment renderer that searches free Wikimedia Commons footage and creates Bengali/English narration.

## What this branch adds

- `studio/render_timeline.py`: a local-media timeline renderer.
- JSON-driven scenes with per-scene source footage, duration, voiceover, sound effects, and animated title overlays.
- Optional background music mixed under the scene audio.
- Exports in 9:16, 16:9, and 1:1 at configurable frame rates.

## Run the timeline renderer

Install FFmpeg and fonts (Noto Sans Bengali is required for Bengali titles), then:

```bash
python -m pip install -r requirements.txt
python studio/render_timeline.py --timeline examples/cinematic_timeline.json --output outputs/final.mp4
```

Relative media paths in the JSON file are resolved from the JSON file's directory.

## Timeline format

Each scene requires `source` and `duration`. Optional `voiceover`, `sfx`, and `overlay` fields add audio and title treatment. The top-level `music` field adds a low-volume music bed.

Example:

```json
{
  "format": "9:16",
  "fps": 30,
  "language": "bn",
  "scenes": [
    {
      "source": "media/scene-01.mp4",
      "duration": 5,
      "voiceover": "media/voice-01.mp3",
      "overlay": {
        "text": "আপনার পরবর্তী ভ্রমণ শুরু হোক",
        "position": "lower-third",
        "animation": "rise",
        "font_size": 58
      },
      "sfx": [{"path": "media/whoosh.wav", "at": 0.2, "volume": 0.3}]
    }
  ],
  "music": {"path": "media/music.mp3", "volume": 0.16}
}
```

Supported overlay positions: `center`, `top`, `lower-third`.
Supported animations: `fade`, `rise`, `slide-left`, `none`.

## Important capability boundary

FFmpeg assembles and edits media; it does not invent photorealistic moving scenes. New AI-generated footage requires a separately connected generation model/service or user-provided clips. The renderer itself is local and does not require paid generation credits. Free stock footage can be used when its license and attribution requirements are checked before publication.

## Next engineering milestones

- Replace the basic Flask page with a mobile-friendly project dashboard and timeline editor.
- Add a creative brief/storyboard JSON planner and prompt export for external AI video models.
- Add subtitle files with word/phrase timing and per-line animation.
- Add render validation, unit tests, and a GitHub Actions timeline-render workflow.
- Add a safe media-license manifest and per-asset attribution report.
