"""Script-to-reel pipeline: local animation or optional stock/AI video, TTS and captions."""
import argparse
from pathlib import Path
from generator import script_to_reel
from tts import generate_voiceover_with_captions
from video_editor import VideoEditor


def read_script(value):
    candidate = Path(value)
    try:
        if len(value) < 240 and candidate.is_file():
            return candidate.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return value.strip()


def build(script, output="outputs/reel.mp4", language="bn", voiceover=True,
          aspect="9:16", music=None, logo=None, use_stock=False, captions=True,
          resolution="1080p", ai_video=False, ai_model="seedance2_5", ai_duration=5,
          ai_scenes=False, max_scenes=6, stock_provider="pixabay", tts_provider="auto"):
    content = read_script(script)
    if not content:
        raise ValueError("Script is empty")
    if ai_video and ai_scenes:
        raise ValueError("Choose either --ai-video or --ai-scenes, not both")
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if ai_video or ai_scenes:
        from runway_video import generate_text_video, generate_storyboard_video
        if aspect == "1:1":
            raise ValueError("Runway Seedance 2.5 text-to-video supports 9:16 or 16:9 in this adapter")
        ratio = {"9:16": "720:1280", "16:9": "1280:720"}[aspect]
        ai_clip = out.with_name(out.stem + ("_storyboard.mp4" if ai_scenes else "_ai.mp4"))
        if ai_scenes:
            video = generate_storyboard_video(
                content, str(ai_clip), ai_model, ratio, ai_duration, max_scenes)
        else:
            video = generate_text_video(content, str(ai_clip), ai_model, ratio, ai_duration)
    else:
        visual = out.with_name(out.stem + "_visual.mp4")
        video = script_to_reel(content, str(visual), aspect, language)

    if use_stock and not (ai_video or ai_scenes):
        try:
            stock_video = out.with_name(out.stem + "_stock.mp4")
            from stock_sources import build_alternative_stock_montage
            candidate = build_alternative_stock_montage(
                content, str(stock_video), aspect, provider=stock_provider)
            if candidate:
                video = candidate
            else:
                print("No stock clips found; using animated graphics instead.")
        except Exception as exc:
            print(f"Stock footage fallback to animated graphics: {exc}")

    voice_path = None
    subtitle_path = None
    if voiceover:
        voice_path = str(out.with_suffix(".voice.mp3"))
        try:
            if captions:
                voice_path, subtitle_path = generate_voiceover_with_captions(
                    content, voice_path, str(out.with_suffix(".srt")), language, provider=tts_provider)
            else:
                from tts import generate_voiceover
                generate_voiceover(content, voice_path, language, provider=tts_provider)
            import subprocess
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "a:0",
                 "-show_entries", "stream=codec_name", "-of", "default=nw=1:nk=1", voice_path],
                capture_output=True, text=True)
            if probe.returncode != 0 or not probe.stdout.strip():
                print("Generated voiceover is not a readable audio stream; retrying with Edge TTS save().")
                from tts import generate_voiceover
                try:
                    Path(voice_path).unlink(missing_ok=True)
                except OSError:
                    pass
                generate_voiceover(content, voice_path, language, provider="edge")
                retry = subprocess.run(
                    ["ffprobe", "-v", "error", "-select_streams", "a:0",
                     "-show_entries", "stream=codec_name", "-of", "default=nw=1:nk=1", voice_path],
                    capture_output=True, text=True)
                if retry.returncode != 0 or not retry.stdout.strip():
                    raise RuntimeError("Edge TTS retry did not produce a valid audio stream: " + retry.stderr[-500:])
        except Exception as exc:
            print(f"Voiceover/caption generation unavailable: {exc}")
            voice_path = None
            subtitle_path = None

    editor = VideoEditor(video)
    if voice_path:
        editor.add_voiceover(voice_path)
    if music:
        editor.add_music(music)
    if logo:
        editor.add_logo(logo)
    if subtitle_path:
        editor.add_subtitle(subtitle_path)
    final = out.with_name(out.stem + "_final" + out.suffix)
    return editor.export(str(final), size=aspect, resolution=resolution)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build a social video from a script")
    ap.add_argument("--script", required=True, help="Text or UTF-8 script file")
    ap.add_argument("--output", default="outputs/animated_reel.mp4")
    ap.add_argument("--language", choices=["bn", "en"], default="bn")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--tts-provider", choices=["auto", "elevenlabs", "edge"], default="auto", help="auto uses ElevenLabs when ELEVENLABS_API_KEY is set; otherwise Edge TTS")
    ap.add_argument("--size", choices=["9:16", "16:9", "1:1"], default="9:16")
    ap.add_argument("--resolution", choices=["1080p", "4k"], default="1080p")
    ap.add_argument("--music")
    ap.add_argument("--logo")
    ap.add_argument("--stock", action="store_true", help="Use downloaded stock footage")
    ap.add_argument("--stock-provider", choices=["auto", "pexels", "pixabay", "coverr", "mixkit", "local", "direct"],
                    default="auto",
                    help="auto tries Pexels/Pixabay APIs, local Coverr/Mixkit clips, local MP4s, then STOCK_VIDEO_URLS")
    ai = ap.add_mutually_exclusive_group()
    ai.add_argument("--ai-video", action="store_true", help="One Runway AI clip; billable")
    ai.add_argument("--ai-scenes", action="store_true", help="One Runway clip per scene; multiple billable generations")
    ap.add_argument("--ai-model", default="seedance2_5")
    ap.add_argument("--ai-duration", type=int, default=5, help="Seconds per AI clip")
    ap.add_argument("--max-scenes", type=int, default=6)
    a = ap.parse_args()
    print(build(a.script, a.output, a.language, not a.no_voice, a.size,
                a.music, a.logo, a.stock, not a.no_captions, a.resolution,
                a.ai_video, a.ai_model, a.ai_duration, a.ai_scenes, a.max_scenes, a.stock_provider, a.tts_provider))
