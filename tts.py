"""Text-to-speech helpers for Video-Render.

Uses Microsoft Edge neural voices through edge-tts. Requires internet access
when generating speech; the resulting MP3 can then be mixed with FFmpeg.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

VOICE_PRESETS = {
    "bn": "bn-BD-NabanitaNeural",
    "en": "en-US-AriaNeural",
}


async def _save_speech(text: str, output: Path, voice: str, rate: str, volume: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, volume=volume)
    await communicate.save(str(output))


def generate_voiceover(
    text: str,
    output: str = "outputs/voiceover.mp3",
    language: str = "bn",
    voice: Optional[str] = None,
    rate: str = "+0%",
    volume: str = "+0%",
) -> str:
    """Generate an MP3 voiceover and return its path."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Voiceover text cannot be empty.")
    if language not in VOICE_PRESETS:
        raise ValueError("language must be 'bn' or 'en'.")

    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    selected_voice = voice or VOICE_PRESETS[language]
    asyncio.run(_save_speech(cleaned, target, selected_voice, rate, volume))
    return str(target)
