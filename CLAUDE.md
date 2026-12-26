# Claude Code Instructions — Video Render Studio

## Mission
Maintain and improve this repository as a reliable, low-cost automated short-form video production pipeline. Prefer real, properly licensed stock footage; use procedural motion graphics only as a clearly logged fallback.

## Before changing code
1. Read `README.md`, `reel.py`, `render4k.py`, `requirements.txt`, `.env.example`, and `example.json`.
2. Inspect the current Git status and recent commit history.
3. Trace the existing pipeline before adding a parallel implementation.
4. Preserve backward compatibility with existing JSON configs unless a migration is documented.

## Production requirements
- Output: vertical 9:16 MP4, H.264 video and AAC audio; configurable resolution, FPS and duration.
- Stock sources: Pixabay API first, Pexels only when configured. Never scrape Mixkit or Coverr. Local licensed footage may be read from the configured stock directory.
- If stock/network access fails, continue with the existing procedural visual fallback and report exactly which source failed.
- Voiceover: use the existing optional Edge TTS integration for Bangla/English when available. Do not claim a voiceover exists unless a non-empty audio file was generated and verified. If TTS fails, log a clear warning and continue without voiceover.
- Audio: mix voice, music and generated SFX without clipping; duck background music under speech when voiceover is present.
- Captions: use only supplied script/scene copy. Never invent package prices, destinations, dates, hotel names, inclusions, claims or dialogue.
- 4K: use `render4k.py` only after a valid master MP4 has been rendered; verify output dimensions and playable duration.
- Keep API keys in environment variables / local `.env`; never print, commit, or expose secrets.

## Required quality checks
After every meaningful change:
1. Run Python syntax compilation on changed Python files.
2. Run available unit/smoke tests.
3. Render a short sample using a safe local/procedural fallback if network access is unavailable.
4. Verify the MP4 with `ffprobe` (video stream, audio stream when expected, dimensions, duration, frame rate).
5. Report tests that could not run and why. Never describe an untested change as verified.

## Workflow for a new Reel
1. Confirm the user-provided brief and source facts.
2. Create a scene/timing plan with hook in the first 0–2.5 seconds and visual changes about every 1.5–3 seconds where appropriate.
3. Keep footage, text, voice, music and SFX as separate layers in the config.
4. Generate voiceover from the approved script, then render the master MP4.
5. Verify the render before creating a 4K upscale.
6. Deliver the actual output file and a concise render report. Do not claim upload or scheduling unless the connected platform confirms it.

## Git discipline
- Work on the requested branch; default is `main` only when explicitly requested.
- Keep commits focused and use descriptive messages.
- Do not overwrite user changes or force-push.
- Do not commit rendered media, credentials, caches, or virtual environments.
- Summarize changed files, commit SHA, test results, and remaining limitations.

## Communication
The user prefers direct Bangla/Banglish updates and expects actual work, not instructions alone. Be concise, distinguish completed work from recommendations, and ask only when an essential decision or permission is missing.
