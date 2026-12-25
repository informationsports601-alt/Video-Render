"""Render a JSON timeline using local media and FFmpeg.

This renderer does not generate new footage. It assembles supplied video/image
assets, voiceovers, sound effects, animated titles, and optional background music.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def ffmpeg_path(path: Path) -> str:
    # Escape values embedded in FFmpeg filter expressions.
    return str(path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def find_font(language: str = "en") -> str:
    candidates = (
        ["/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
         "/usr/share/fonts/truetype/noto/NotoSansBengaliUI-Regular.ttf"]
        if language == "bn" else []
    ) + ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    found = shutil.which("fc-match")
    if found:
        result = subprocess.run(
            ["fc-match", "-f", "%{file}", "Noto Sans Bengali" if language == "bn" else "DejaVu Sans"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        if result and Path(result).is_file():
            return result
    raise RuntimeError("No suitable font found. Install fonts-noto-core and fonts-dejavu-core.")


def overlay_filter(text_file: Path, font: str, overlay: dict, width: int, height: int) -> str:
    position = overlay.get("position", "lower-third")
    positions = {
        "center": ("(w-text_w)/2", "(h-text_h)/2"),
        "top": ("(w-text_w)/2", "h*0.14"),
        "lower-third": ("(w-text_w)/2", "h*0.72-text_h/2"),
    }
    if position not in positions:
        raise ValueError(f"Unsupported overlay position: {position}")
    x, y = positions[position]
    animation = overlay.get("animation", "fade")
    if animation == "rise":
        y = f"({y})+if(lt(t\\,0.55)\\,(1-t/0.55)*80\\,0)"
        alpha = "min(1\\,t/0.4)"
    elif animation == "slide-left":
        x = f"({x})+if(lt(t\\,0.5)\\,(1-t/0.5)*w*0.14\\,0)"
        alpha = "min(1\\,t/0.35)"
    elif animation == "fade":
        alpha = "min(1\\,t/0.45)"
    elif animation == "none":
        alpha = "1"
    else:
        raise ValueError(f"Unsupported overlay animation: {animation}")
    size = int(overlay.get("font_size", 62))
    color = overlay.get("color", "white")
    box_color = overlay.get("box_color", "black@0.42")
    return (
        f"drawtext=fontfile='{ffmpeg_path(Path(font))}':"
        f"textfile='{ffmpeg_path(text_file)}':expansion=none:"
        f"fontcolor={color}:fontsize={size}:x={x}:y={y}:alpha='{alpha}':"
        f"box=1:boxcolor={box_color}:boxborderw=26:line_spacing=14"
    )


def render_scene(scene: dict, index: int, work: Path, output: Path,
                 width: int, height: int, fps: int, font: str) -> Path:
    source = Path(scene["source"])
    if not source.is_file():
        raise FileNotFoundError(f"Scene {index + 1} source not found: {source}")
    duration = float(scene["duration"])
    if duration <= 0 or duration > 120:
        raise ValueError(f"Scene {index + 1} duration must be between 0 and 120 seconds")

    is_image = source.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    command = ["ffmpeg", "-y"]
    if is_image:
        command += ["-loop", "1", "-framerate", str(fps), "-i", str(source)]
    else:
        command += ["-stream_loop", "-1", "-i", str(source)]

    audio_inputs: list[tuple[int, float, float]] = []
    for item in ([{"path": scene["voiceover"], "volume": 1.0, "at": 0}]
                 if scene.get("voiceover") else []) + scene.get("sfx", []):
        audio_path = Path(item["path"])
        if not audio_path.is_file():
            raise FileNotFoundError(f"Audio asset not found: {audio_path}")
        input_index = len(audio_inputs) + 1
        command += ["-i", str(audio_path)]
        audio_inputs.append((input_index, float(item.get("volume", 1.0)),
                             max(0.0, float(item.get("at", 0.0)))))

    # A silent bed ensures every scene has a predictable audio stream.
    silent_index = len(audio_inputs) + 1
    command += ["-f", "lavfi", "-t", str(duration), "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000"]

    filters = [
        f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,fps={fps},trim=duration={duration},setpts=PTS-STARTPTS[v0]"
    ]
    overlay = scene.get("overlay") or {}
    if overlay.get("text"):
        text_file = work / f"title-{index}.txt"
        text_file.write_text(str(overlay["text"]), encoding="utf-8")
        filters.append(f"[v0]{overlay_filter(text_file, font, overlay, width, height)}[v]")
        video_label = "[v]"
    else:
        video_label = "[v0]"

    audio_labels = []
    for input_index, volume, at in audio_inputs:
        delay_ms = round(at * 1000)
        label = f"aud{input_index}"
        filters.append(
            f"[{input_index}:a]volume={volume},adelay={delay_ms}|{delay_ms},"
            f"aresample=48000,aformat=channel_layouts=stereo[{label}]"
        )
        audio_labels.append(f"[{label}]")
    filters.append(f"[{silent_index}:a]atrim=duration={duration},asetpts=PTS-STARTPTS[bed]")
    audio_labels.insert(0, "[bed]")
    filters.append(
        "".join(audio_labels) +
        f"amix=inputs={len(audio_labels)}:duration=longest:dropout_transition=0,"
        f"atrim=duration={duration},alimiter=limit=0.96[a]"
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    run(command + ["-filter_complex", ";".join(filters),
                   "-map", video_label, "-map", "[a]", "-t", str(duration),
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                   "-movflags", "+faststart", str(output)])
    return output


def render_timeline(config_path: str, output_path: str) -> str:
    config_file = Path(config_path)
    config = json.loads(config_file.read_text(encoding="utf-8"))
    size = config.get("format", "9:16")
    if size not in SIZES:
        raise ValueError("format must be 9:16, 16:9, or 1:1")
    width, height = SIZES[size]
    fps = int(config.get("fps", 30))
    if not 1 <= fps <= 60:
        raise ValueError("fps must be between 1 and 60")
    scenes = config.get("scenes", [])
    if not scenes:
        raise ValueError("Timeline must contain at least one scene")

    # Resolve relative media paths from the JSON file's directory.
    for scene in scenes:
        for key in ("source", "voiceover"):
            if scene.get(key):
                candidate = Path(scene[key])
                scene[key] = str(candidate if candidate.is_absolute() else config_file.parent / candidate)
        for item in scene.get("sfx", []):
            candidate = Path(item["path"])
            item["path"] = str(candidate if candidate.is_absolute() else config_file.parent / candidate)

    music = config.get("music")
    if music and music.get("path"):
        candidate = Path(music["path"])
        music["path"] = str(candidate if candidate.is_absolute() else config_file.parent / candidate)

    language = config.get("language", "en")
    font = find_font(language)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="video-render-") as temp:
        work = Path(temp)
        clips = []
        for index, scene in enumerate(scenes):
            clip = work / f"scene-{index:03d}.mp4"
            render_scene(scene, index, work, clip, width, height, fps, font)
            clips.append(clip)

        concat_file = work / "concat.txt"
        concat_file.write_text(
            "".join(f"file '{clip.as_posix()}'\n" for clip in clips), encoding="utf-8"
        )
        assembled = work / "assembled.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
             "-c", "copy", "-movflags", "+faststart", str(assembled)])

        if music and music.get("path"):
            music_path = Path(music["path"])
            if not music_path.is_file():
                raise FileNotFoundError(f"Music asset not found: {music_path}")
            volume = float(music.get("volume", 0.18))
            run(["ffmpeg", "-y", "-i", str(assembled), "-stream_loop", "-1", "-i", str(music_path),
                 "-filter_complex",
                 f"[0:a]volume=1[voice];[1:a]volume={volume}[music];"
                 "[voice][music]amix=inputs=2:duration=first:dropout_transition=2,"
                 "alimiter=limit=0.96[a]",
                 "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                 "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)])
        else:
            shutil.copy2(assembled, output)

    return str(output)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a multi-scene video timeline")
    parser.add_argument("--timeline", required=True, help="Path to a JSON timeline")
    parser.add_argument("--output", default="outputs/studio-render.mp4")
    args = parser.parse_args()
    print(render_timeline(args.timeline, args.output))


if __name__ == "__main__":
    main()
