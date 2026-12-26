# Stock footage fixes (tested locally with FFmpeg 6.1.1)

1. Montage build always failed: the concat listing wrote a literal \n instead of a newline, so FFmpeg could not open any clip. The pipeline then silently fell back to animated graphics. Fixed.
2. API downloads were not validated: an HTML error page saved as .mp4 would have passed. Every download is now probed with ffprobe and deleted if invalid (CLAUDE.md step 4).
3. One failing clip aborted the whole Pixabay/Pexels search. Failures are now skipped per clip.
4. Manifests: Pixabay entries now include creator and license URL; Pexels entries include license URL.
5. New tests/test_stock_providers.py (6 tests, all passing locally).

Not verified: live Pexels/Pixabay API calls (no network or API keys in this environment).
Apply by copying stock_sources.py to the repo root and tests/test_stock_providers.py to tests/.


## Render verification trigger

A new push after the inline-script path fix requests a fresh GitHub Actions render run so the corrected pipeline can be verified.
