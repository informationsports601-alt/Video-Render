# TASK — ShohorFly Animated/Stock Reel Pipeline

Read `ShohorFly_Studio_Pro.txt` first. Follow its brand, retention, language, safe-zone and evidence rules.

Create a 15–20 second, 9:16 (1080x1920) Santorini travel Reel for ShohorFly.

## Footage source policy — PIXABAY ONLY
1. Search Pixabay for licensed VIDEO clips: Santorini sunset, Oia white houses, caldera sea view, Aegean boat.
2. Pixabay is the only permitted stock-footage provider. Use only video files retrieved from Pixabay and its official video CDN hosts.
3. Download 4–6 suitable Pixabay VIDEO clips into `assets/stock/downloads/`. Verify every file with ffprobe. Reject HTML, zero-byte, still-image, corrupt or non-video files.
4. If Pixabay has no suitable downloadable video, DO NOT use any photos, still images, image slideshow, stock-photo montage or static picture. Instead create a fully animated motion-graphics video with FFmpeg: animated vector shapes, moving gradients, parallax-style geometric layers, animated route/map lines, wave patterns, kinetic typography and transitions. All visual elements must move; the result must be a video, not a sequence of still pictures.
5. Never use paid, watermarked or unlicensed assets. Do not claim a clip is licensed unless its source page and license are verified.

## Source manifest
Write `assets/stock/sources.json` with provider, source page URL, creator, license URL and retrieval date for every downloaded Pixabay stock video. If animation fallback is used, record that the video was generated locally with FFmpeg and list the generated scenes/assets; do not invent stock source metadata.

## Voiceover and on-screen text — BILINGUAL AND NATURAL
- The voiceover MUST include both Bangla and English, blended naturally in conversational Banglish/code-switching. Do not make it sound like two separate robotic translations or word-for-word translated sentences.
- Use fluent, locally natural Bangladeshi Bangla pronunciation and clear, idiomatic English phrases. Keep sentence rhythm, pauses and emphasis suitable for a real travel creator speaking to a Bangladeshi audience.
- Write the narration like spoken language, not formal written copy. Avoid awkward literal translations, repetitive phrases, exaggerated sales language and unnatural pronunciation.
- Use an available local or configured TTS engine/voice that can speak Bangla and English naturally. If one voice cannot handle both languages well, use compatible Bangla and English voice segments with consistent tone, pacing and loudness; make transitions seamless.
- Include BOTH Bangla-script and English on-screen text. Text must be short, readable, idiomatic and synchronized to the matching narration/scene. Do not use awkward machine-translated wording.
- Save the final narration audio and the exact voiceover script as project assets. Keep captions/subtitles synchronized to the actual spoken words.
- Use FFmpeg to assemble/render the video, mix voiceover with background music/SFX when available, and normalize audio. Keep narration clear and dominant.
- If no suitable bilingual TTS engine or voice is available, report the exact blocker and setup needed; do not claim a voiceover exists when it does not.

## Edit requirements
- Hook within the first 2 seconds; visual change or motion beat every 1.5–3 seconds.
- Keep all text within Instagram Reels safe margins.
- Do not invent package price, dates, inclusions, hotel/flight details or booking claims. For this destination showcase, use general travel inspiration and a clear ShohorFly DM CTA.

## Output and verification
- Render: `outputs/santorini_reel_final.mp4`
- Verify with ffprobe: duration 15–20 seconds, 1080x1920, valid video stream, valid audio stream, and voiceover audible/present.
- Confirm the output file exists and is non-zero before reporting success.
- Report whether Pixabay or FFmpeg motion-graphics fallback was used, TTS engine/voice setup, confirmation that narration contains natural Bangla + English, confirmation of Bangla + English on-screen text, exact output path and any blockers.

## Security
- Check whether `PIXABAY_API_KEY` is configured without printing its value.
- Never print, commit, log or embed API keys in source files, manifests, logs or outputs.
- Do not use paid AI generation or paid/watermarked stock.
