# TASK — ShohorFly Animated/Stock Reel Pipeline

Read `ShohorFly_Studio_Pro.txt` first. Follow its brand, retention, language, safe-zone and evidence rules.

Create a 15–20 second, 9:16 (1080x1920) Santorini travel Reel for ShohorFly.

## Footage source policy — PIXABAY ONLY
1. Search Pixabay for licensed VIDEO clips: Santorini sunset, Oia white houses, caldera sea view, Aegean boat.
2. Pexels is explicitly prohibited. Do not access, search, download from, or use Pexels or its CDN.
3. Download 4–6 suitable Pixabay VIDEO clips into `assets/stock/downloads/`. Verify every file with ffprobe. Reject HTML, zero-byte, still-image, corrupt or non-video files.
4. If Pixabay has no suitable downloadable video, DO NOT use any photos, still images, image slideshow, stock-photo montage or static picture. Instead create a fully animated motion-graphics video with FFmpeg: animated vector shapes, moving gradients, parallax-style geometric layers, animated route/map lines, wave patterns, kinetic typography and transitions. All visual elements must move; the result must be a video, not a sequence of still pictures.
5. Never use paid, watermarked or unlicensed assets. Do not claim a clip is licensed unless its source page and license are verified.

## Source manifest
Write `assets/stock/sources.json` with provider, source page URL, creator, license URL and retrieval date for every downloaded Pixabay stock video. If animation fallback is used, record that the video was generated locally with FFmpeg and list the generated scenes/assets; do not invent stock source metadata.

## Edit and audio requirements
- Hook within the first 2 seconds; visual change or motion beat every 1.5–3 seconds.
- Include readable Bangla AND English on-screen text, with safe margins for Reels.
- Include a natural Bangla voiceover. Use an available local or configured TTS engine; save the generated narration audio as a project asset. Do not substitute silent text for voiceover.
- Use FFmpeg to assemble/render the video, mix voiceover with background music/SFX when available, and normalize audio. Keep narration clear and dominant.
- If no usable TTS engine or voice is available, report the exact blocker and setup needed; do not claim a voiceover exists when it does not.
- Do not invent package price, dates, inclusions, hotel/flight details or booking claims. For this destination showcase, use general travel inspiration and a clear ShohorFly DM CTA.

## Output and verification
- Render: `outputs/santorini_reel_final.mp4`
- Verify with ffprobe: duration 15–20 seconds, 1080x1920, valid video stream, valid audio stream, and voiceover audible/present.
- Confirm the output file exists and is non-zero before reporting success.
- Report whether Pixabay or FFmpeg motion-graphics fallback was used, voiceover/TTS engine, text languages, exact output path and any blockers.

## Security
- Check whether `PIXABAY_API_KEY` is configured without printing its value.
- Never print, commit, log or embed API keys in source files, manifests, logs or outputs.
- Do not use paid AI generation or paid/watermarked stock.
