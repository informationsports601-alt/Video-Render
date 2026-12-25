"""Bangla/English TTS with ElevenLabs (preferred when configured) and Edge TTS fallback."""
from __future__ import annotations
import asyncio
import base64
import os
from pathlib import Path
from typing import Optional

EDGE_VOICE_PRESETS = {"bn": "bn-BD-NabanitaNeural", "en": "en-US-AriaNeural"}
ELEVEN_VOICE_PRESETS = {
    "bn": "qpnwNT1EYkNXCvF4DRhH",  # Shimul — warm, clear Bangla narrator
    "en": "TX3LPaxmHKxFdv7VOQHJ",  # Liam — energetic social-media narrator
}


def _provider(provider: str) -> str:
    if provider not in {"auto", "elevenlabs", "edge"}:
        raise ValueError("provider must be auto, elevenlabs, or edge")
    if provider == "auto":
        return "elevenlabs" if os.getenv("ELEVENLABS_API_KEY") else "edge"
    if provider == "elevenlabs" and not os.getenv("ELEVENLABS_API_KEY"):
        raise RuntimeError("Set ELEVENLABS_API_KEY in your environment/GitHub Actions secrets.")
    return provider


def _elevenlabs_speech(text: str, output: Path, language: str, voice: Optional[str] = None):
    import requests
    voice_id = voice or os.getenv(f"ELEVENLABS_VOICE_ID_{language.upper()}") or ELEVEN_VOICE_PRESETS[language]
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps"
    response = requests.post(
        url,
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
        json={
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True},
        },
        timeout=120,
    )
    if not response.ok:
        raise RuntimeError(f"ElevenLabs TTS failed ({response.status_code}): {response.text[:500]}")
    data = response.json()
    audio = data.get("audio_base64")
    if not audio:
        raise RuntimeError("ElevenLabs response did not contain audio_base64.")
    output.write_bytes(base64.b64decode(audio))
    return data.get("alignment") or data.get("normalized_alignment") or {}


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


def _alignment_boundaries(alignment):
    chars = alignment.get("characters", [])
    starts = alignment.get("character_start_times_seconds", [])
    ends = alignment.get("character_end_times_seconds", [])
    words, current = [], {"text": "", "start": None, "end": None}
    for char, start, end in zip(chars, starts, ends):
        if char.isspace():
            if current["text"]:
                words.append({"text": current["text"], "start": current["start"], "duration": max(0.01, current["end"] - current["start"])})
                current = {"text": "", "start": None, "end": None}
        else:
            if current["start"] is None:
                current["start"] = float(start)
            current["text"] += char
            current["end"] = float(end)
    if current["text"]:
        words.append({"text": current["text"], "start": current["start"], "duration": max(0.01, current["end"] - current["start"])})
    return words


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
        caption = " ".join(item["text"] for item in group if item["text"]).strip()
        if caption:
            entries.append(f"{index}\n{stamp(start)} --> {stamp(max(start + .08, end))}\n{caption}\n")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(entries), encoding="utf-8")
    return str(output)


def generate_voiceover(text: str, output: str = "outputs/voiceover.mp3",
                       language: str = "bn", voice: Optional[str] = None,
                       rate: str = "+0%", volume: str = "+0%", provider: str = "auto") -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Voiceover text cannot be empty.")
    if language not in EDGE_VOICE_PRESETS:
        raise ValueError("language must be 'bn' or 'en'.")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    selected = _provider(provider)
    if selected == "elevenlabs":
        try:
            _elevenlabs_speech(cleaned, target, language, voice)
        except Exception as exc:
            print(f"ElevenLabs unavailable; falling back to Edge TTS: {exc}")
            asyncio.run(_save_speech(cleaned, target, EDGE_VOICE_PRESETS[language], rate, volume))
    else:
        asyncio.run(_save_speech(cleaned, target, voice or EDGE_VOICE_PRESETS[language], rate, volume))
    return str(target)


def generate_voiceover_with_captions(text: str, output="outputs/voiceover.mp3",
                                     subtitle_output="outputs/captions.srt",
                                     language="bn", voice: Optional[str] = None,
                                     rate="+0%", volume="+0%", provider="auto"):
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Voiceover text cannot be empty.")
    if language not in EDGE_VOICE_PRESETS:
        raise ValueError("language must be 'bn' or 'en'.")
    audio = Path(output)
    audio.parent.mkdir(parents=True, exist_ok=True)
    selected = _provider(provider)
    if selected == "elevenlabs":
        try:
            alignment = _elevenlabs_speech(cleaned, audio, language, voice)
            boundaries = _alignment_boundaries(alignment)
        except Exception as exc:
            print(f"ElevenLabs unavailable; falling back to Edge TTS: {exc}")
            boundaries = asyncio.run(_save_speech_and_boundaries(
                cleaned, audio, EDGE_VOICE_PRESETS[language], rate, volume))
    else:
        boundaries = asyncio.run(_save_speech_and_boundaries(
            cleaned, audio, voice or EDGE_VOICE_PRESETS[language], rate, volume))

    # Some Edge voices/regions return audio but no WordBoundary events.
    # Keep captions usable by estimating chunk timing from the actual audio duration.
    if not boundaries:
        import subprocess
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
            capture_output=True, text=True, check=True,
        )
        duration = float(probe.stdout.strip())
        tokens = cleaned.split()
        if not tokens or duration <= 0:
            raise RuntimeError("Cannot create captions: empty text or invalid audio duration.")
        chunk_size = 3 if language == "bn" else 5
        chunks = [tokens[i:i + chunk_size] for i in range(0, len(tokens), chunk_size)]
        boundaries = []
        cursor = 0.0
        for index, chunk in enumerate(chunks):
            end = duration * (index + 1) / len(chunks)
            boundaries.append({
                "text": " ".join(chunk),
                "start": cursor,
                "duration": max(0.08, end - cursor),
            })
            cursor = end

    subtitle = _write_word_srt(boundaries, Path(subtitle_output), words_per_caption=1)
    return str(audio), subtitle
