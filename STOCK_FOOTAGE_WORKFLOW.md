# Claude Code stock-footage setup

This repository can be used by Claude Code to search, download, and edit royalty-free stock footage, but Claude must run in an environment with outbound network access.

## 1. Connect the repository
In Claude, open **Code** (or https://claude.ai/code), connect GitHub, and select `informationsports601-alt/Video-Render`. Start a Claude Code session in that repository. Claude Code on the web requires an eligible Claude plan and GitHub access.

## 2. Enable internet for cloud sessions
Open the Cloud environment settings for the session. Set Network access to **Full**, or use **Custom** and allow the following hosts:
- `api.pexels.com`
- `videos.pexels.com`
- `pixabay.com`
- `coverr.co`
- `mixkit.co`
- `cdn.coverr.co`
- `assets.mixkit.co`

A repository file cannot override Anthropic's cloud network policy. If the environment blocks outbound access, downloads will fail even if the code is correct.

## 3. Add API keys as environment secrets
For automatic API search/download, create API keys from the official provider websites and add them to the Claude Code cloud environment's environment variables/secrets:
- `PEXELS_API_KEY` — Pexels API key
- `PIXABAY_API_KEY` — Pixabay API key

Keep keys in the cloud environment's secret manager. Do not put keys in source files, chat messages, or Git commits. Pexels and Pixabay download adapters are now included in `stock_sources.py`; the CLI accepts `--stock-provider pexels` or `pixabay`. Coverr and Mixkit are currently supported as local-file folders only, not automatic API providers.

## 4. Give Claude this task
```text
Read CLAUDE.md and STOCK_FOOTAGE_WORKFLOW.md. Check network access and configured PEXELS_API_KEY / PIXABAY_API_KEY without printing secret values. Implement and test a Pexels API downloader alongside the existing Pixabay downloader, preserving current CLI compatibility. Then create a 15–20 second 9:16 Santorini travel Reel: search for sunset, Oia white houses, caldera/sea and boat footage; download 4–6 relevant licensed clips; verify each with ffprobe; create a source/license manifest; edit with animated text, Bangla voiceover, captions, music and SFX; render and verify the final MP4. Do not use paid AI generation or paid/watermarked stock. If network access or API credentials are missing, report the exact missing setup and do not pretend downloads happened.
```

## Important
- Claude Code is the coding/terminal agent; ordinary Claude chat does not automatically run shell commands in your GitHub repository.
- Cloud sessions run in Anthropic-managed infrastructure by default. Your phone's browser connection does not itself grant the cloud VM internet access.
- The generated MP4 is a build artifact. Do not commit large video files to GitHub; provide the artifact through Claude's session output or a release/storage workflow.
