"""Script-to-reel pipeline: animated scenes, optional stock clips, TTS and music."""
import argparse
import os
import re
import subprocess
from pathlib import Path

from generator import script_to_reel
from tts import generate_voiceover
from editor import VideoEditor


def read_script(value):
    candidate = Path(value)
    try:
        if len(value) < 240 and candidate.is_file():
            return candidate.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return value.strip()


def build(script, output="outputs/reel.mp4", language="bn", voiceover=True,
          aspect="9:16", music=None, logo=None, use_stock=False):
    content = read_script(script)
    if not content:
        raise ValueError("Script is empty")
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    base = out.with_name(out.stem + "_visual.mp4")
    video = script_to_reel(content, str(base), aspect, language)

    # Stock footage is optional and only attempted when explicitly requested.
    # If no API key or matching footage is available, retain the generated visual.
    if use_stock:
        try:
            from stock_footage import build_stock_montage
            stock_video = out.with_name(out.stem + "_stock.mp4")
            clips = build_stock_montage(content, str(stock_video), aspect)
            if clips:
                video = clips
        except Exception as exc:
            print(f"Stock footage fallback to animated graphics: {exc}")

    voice_path = None
    if voiceover:
        voice_path = str(out.with_suffix(".voice.mp3"))
        try:
            generate_voiceover(content, voice_path, language)
        except Exception as exc:
            print(f"Voiceover unavailable; continuing without it: {exc}")
            voice_path = None

    editor = VideoEditor(video)
    if voice_path:
        editor.add_voiceover(voice_path)
    if music:
        editor.add_music(music)
    if logo:
        editor.add_logo(logo)
    final = out.with_name(out.stem + "_final" + out.suffix)
    return editor.export(str(final), aspect)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build a complete social video from a script")
    ap.add_argument("--script", required=True, help="Text or UTF-8 script file")
    ap.add_argument("--output", default="outputs/animated_reel.mp4")
    ap.add_argument("--language", choices=["bn", "en"], default="bn")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")
    ap.add_argument("--music")
    ap.add_argument("--logo")
    ap.add_argument("--stock", action="store_true", help="Try Pexels stock footage; needs PEXELS_API_KEY")
    args = ap.parse_args()
    print(build(args.script, args.output, args.language, not args.no_voice,
                args.size, args.music, args.logo, args.stock))
