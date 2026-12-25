"""Bangla/English neural TTS with optional word-boundary subtitle export."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import Optional

VOICE_PRESETS = {"bn": "bn-BD-NabanitaNeural", "en": "en-US-AriaNeural"}


async def _save_speech(text: str, output: Path, voice: str, rate: str, volume: str) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, volume=volume)
    await communicate.save(str(output))


async def _save_speech_and_boundaries(text: str, output: Path, voice: str, rate: str, volume: str):
    import edge_tts
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, volume=volume)
    boundaries = []
    with output.open("wb") as audio_file:
        async for event in communicate.stream():
            if event["type"] == "Audio":
                audio_file.write(event["data"])
            elif event["type"] == "WordBoundary":
                boundaries.append({
                    "text": event.get("text", ""),
                    "start": int(event.get("offset", 0)) / 10_000_000,
                    "duration": int(event.get("duration", 0)) / 10_000_000,
                })
    return boundaries


def _write_word_srt(boundaries, output: Path, words_per_caption=4):
    groups = [boundaries[i:i + words_per_caption] for i in range(0, len(boundaries), words_per_caption)]
    def stamp(seconds):
        ms = max(0, int(seconds * 1000))
        hours, ms = divmod(ms, 3_600_000)
        minutes, ms = divmod(ms, 60_000)
        secs, ms = divmod(ms, 1000)
        return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"
    entries = []
    for index, group in enumerate(groups, 1):
        start = group[0]["start"]
        end = group[-1]["start"] + group[-1]["duration"]
        text = " ".join(item["text"] for item in group if item["text"]).strip()
        if text:
            entries.append(f"{index}\n{stamp(start)} --> {stamp(max(start + .08, end))}\n{text}\n")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(entries), encoding="utf-8")
    return str(output)


def generate_voiceover(text: str, output: str = "outputs/voiceover.mp3",
                       language: str = "bn", voice: Optional[str] = None,
                       rate: str = "+0%", volume: str = "+0%") -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Voiceover text cannot be empty.")
    if language not in VOICE_PRESETS:
        raise ValueError("language must be 'bn' or 'en'.")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_save_speech(cleaned, target, voice or VOICE_PRESETS[language], rate, volume))
    return str(target)


def generate_voiceover_with_captions(text: str, output="outputs/voiceover.mp3",
                                     subtitle_output="outputs/captions.srt",
                                     language="bn", voice: Optional[str] = None,
                                     rate="+0%", volume="+0%"):
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Voiceover text cannot be empty.")
    if language not in VOICE_PRESETS:
        raise ValueError("language must be 'bn' or 'en'.")
    audio = Path(output)
    audio.parent.mkdir(parents=True, exist_ok=True)
    boundaries = asyncio.run(_save_speech_and_boundaries(
        cleaned, audio, voice or VOICE_PRESETS[language], rate, volume))
    subtitle = _write_word_srt(boundaries, Path(subtitle_output))
    return str(audio), subtitle
