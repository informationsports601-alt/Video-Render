# CLAUDE.md — Video-Render agent instructions

## Project goal
This repository is a local/cloud video production workspace. When asked to make a Reel, do the work in this repository: obtain permitted stock footage, render the video, inspect the output, and report the exact output path. Do not merely give the user instructions or ask them to download clips manually when network access and configured API credentials are available.

## Network and stock footage
- Before sourcing footage, check whether the current Claude Code environment has outbound network access.
- For Claude Code cloud sessions, if requests to stock APIs fail with DNS, connection, or network-policy errors, explain that the user must enable Full network access or add these hosts to the environment's Custom allowed domains: `api.pexels.com`, `videos.pexels.com`, `pixabay.com`, `coverr.co`, `mixkit.co`, `cdn.coverr.co`, `assets.mixkit.co`.
- Never claim a clip was downloaded unless the file exists and can be probed with ffprobe.
- Prefer official Pexels and Pixabay APIs. Use `PEXELS_API_KEY` and `PIXABAY_API_KEY` environment variables. Never hardcode, print, commit, or expose API keys. Do not ask the user to paste a key into source code.
- If Pexels credentials are unavailable, try Pixabay if its key is configured. If neither API is configured, explain exactly which key is missing and continue with already-present local footage if possible.
- Do not scrape sites in ways that violate their terms or bypass login, paywalls, or anti-bot controls. Do not use iStock/Getty or other paid/watermarked footage unless explicitly requested.
- Check each source's current license and retain source URLs/creator attribution/license notes in a manifest alongside downloaded clips. Do not assume every result is commercially usable.
- Search relevant footage terms in English (for example: Santorini sunset, Oia white houses, Santorini caldera, Greece sea boat, Greek island aerial). Prefer vertical footage; crop landscape footage to 9:16 when necessary.

## Production workflow
1. Read the existing README, pipeline, stock source module, and tests before changing code.
2. Inspect the user's requested destination, duration, language, aspect ratio, and assets. Make sensible defaults when nonessential details are missing.
3. Search and download 3–8 relevant clips into an ignored working folder such as `assets/stock/downloads/`; never commit large video binaries.
4. Probe every downloaded clip with ffprobe; reject HTML/error pages, zero-byte files, corrupt media, and unrelated footage.
5. Build a retention-first edit: hook in the first 1–2 seconds, visual changes every 1.5–3 seconds, legible animated titles, evidence-grounded narration, captions, music and SFX.
6. Use the existing Python/FFmpeg pipeline where appropriate. Preserve current CLI compatibility and do not trigger paid AI video generation unless the user explicitly approves it.
7. Render the final MP4, then verify duration, dimensions, audio/video streams, and playback decodability with ffprobe/FFmpeg.
8. Save a source manifest (source page URL, creator, download URL if permitted, license page, retrieval date) with the project.
9. Report the exact output path, what was actually completed, and any remaining blockers. Never claim an upload, schedule, or render succeeded unless verified.

## Commands and conventions
- Install dependencies from `requirements.txt` and use FFmpeg already available in the environment.
- Existing entry point: `python pipeline.py --script <script> --stock --stock-provider pixabay --size 9:16`.
- Pixabay currently requires `PIXABAY_API_KEY`. Coverr/Mixkit are local-folder providers in the current implementation; do not claim automatic search/download support for them unless you implement and test it.
- Keep secrets in environment variables or the Claude cloud environment's secret manager. Keep generated media and `.env` files out of Git.
- Run relevant tests after edits. Add tests for new download/search behavior using mocked HTTP responses; tests must not require real API keys or consume paid services.
