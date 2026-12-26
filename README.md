# ShohorFly Studio Pro — Video-Render

This repository is the ShohorFly travel-Reel workspace. Core files:

- `ShohorFly_Studio_Pro.txt` — brand role, retention-first editing standards, natural bilingual voice and output checklist.
- `TASK.md` — production brief for the Santorini 15–20 second Reel.
- `README.md` — setup and workflow notes.
- `assets/stock/sources.json` — stock-footage provenance manifest (starts empty).

## Visual source policy — PIXABAY ONLY

Use licensed VIDEO footage from Pixabay. **Pexels is prohibited and must not be accessed or used.** If Pixabay has no suitable video, create a fully animated motion-graphics video with FFmpeg. **Do not use photos, still images or image slideshows as fallback.**

## Voiceover and text

Every Reel must include **natural Bangla + English voiceover**, blended conversationally in Banglish/code-switching—not robotic or word-for-word translation. Use clear Bangladeshi Bangla pronunciation and idiomatic English. If one TTS voice cannot handle both languages naturally, use compatible voice segments with consistent tone and seamless transitions.

On-screen text must include **both Bangla script and English**, be short, idiomatic, readable and synchronized with the narration. Save the exact narration script and generated audio as project assets. Mix/render with FFmpeg and keep narration clear above music/SFX. If a suitable bilingual TTS voice is unavailable, report the precise setup blocker; never claim audio was generated when it was not.

## Setup

1. Provide network access to `pixabay.com` and the official video CDN hosts returned by Pixabay.
2. Configure `PIXABAY_API_KEY` as an environment secret. Never commit secrets.
3. Ensure FFmpeg and ffprobe are installed. Configure a Bangla- and English-capable TTS voice/engine for natural bilingual narration.

## Run

Open the repository in your coding agent and run the instructions in `TASK.md`.

## Expected output

- `outputs/santorini_reel_final.mp4` — final rendered video (do not commit large generated media unless explicitly requested).
- `assets/stock/downloads/` — downloaded licensed Pixabay video clips, if available.
- `assets/stock/sources.json` — source/license manifest or local animation-fallback record.
- Narration script and bilingual Bangla-English voiceover audio assets.
