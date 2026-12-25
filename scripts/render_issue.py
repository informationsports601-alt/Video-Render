import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from gtts import gTTS

SIZES = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
}
SCENE_RE = re.compile(r"^\s*(\d+)\s*[–-]\s*(\d+)\s*sec\s*\|\s*(.+)$", re.I)
VOICE_RE = re.compile(r"Voiceover\s*:\s*[“\"']?(.*?)[”\"']?\s*$", re.I)
OVERLAY_RE = re.compile(r"Overlay\s*:\s*(.*)$", re.I)


def parse_issue_body(body: str):
    settings = {"language": "bn", "size": "9:16", "duration": "15"}
    for line in body.splitlines():
        m = re.fullmatch(r"\s*(language|size|duration)\s*:\s*(.*?)\s*", line, re.I)
        if m:
            settings[m.group(1).lower()] = m.group(2)
    language = settings["language"].lower()
    size = settings["size"]
    duration = int(settings["duration"])
    if language not in {"bn", "en"}:
        raise ValueError("language must be bn or en")
    if size not in SIZES:
        raise ValueError("size must be 9:16, 16:9, or 1:1")
    if not 1 <= duration <= 60:
        raise ValueError("duration must be between 1 and 60 seconds")

    scenes = []
    current = None
    for line in body.splitlines():
        m = SCENE_RE.match(line)
        if m:
            if current:
                scenes.append(current)
            current = {"start": int(m.group(1)), "end": int(m.group(2)),
                       "title": m.group(3).strip(), "voice": "", "overlay": ""}
            continue
        if current:
            vm = VOICE_RE.search(line)
            om = OVERLAY_RE.search(line)
            if vm:
                current["voice"] = vm.group(1).strip()
            elif om:
                current["overlay"] = om.group(1).strip()
    if current:
        scenes.append(current)

    scenes = [s for s in scenes if s["end"] > s["start"] and (s["voice"] or s["overlay"])]
    if not scenes:
        script = "\n".join(
            line for line in body.splitlines()
            if not re.match(r"\s*(language|size|duration)\s*:", line, re.I)
        ).strip()
        scenes = [{"start": 0, "end": duration, "title": "Your story",
                   "voice": script[:1000], "overlay": script[:160]}]
    if len(scenes) > 12:
        raise ValueError("Maximum 12 scenes per render")
    return scenes, language, duration, size


def run(command):
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def render(body: str, output: Path):
    scenes, language, total_duration, size = parse_issue_body(body)
    width, height = SIZES[size]
    work = output.parent / "render-work"
    work.mkdir(parents=True, exist_ok=True)
    font = "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf"
    if not Path(font).exists():
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    palette = ["#102A43", "#164E63", "#1E3A5F", "#0F766E", "#243B53", "#134E4A"]
    clips = []
    for i, scene in enumerate(scenes):
        start = max(0, scene["start"])
        end = min(total_duration, scene["end"])
        length = end - start
        if length <= 0:
            continue
        voice_text = scene["voice"] or scene["overlay"] or scene["title"]
        voice_path = work / f"voice-{i}.mp3"
        gTTS(text=voice_text, lang=language).save(str(voice_path))

        overlay = scene["overlay"] or scene["title"]
        overlay_path = work / f"overlay-{i}.txt"
        overlay_path.write_text("\n".join(textwrap.wrap(overlay, width=22 if size == "9:16" else 34)), encoding="utf-8")
        clip = work / f"scene-{i}.mp4"
        color = palette[i % len(palette)]
        # Slow background motion, readable title card, synchronized spoken scene.
        vf = (
            f"drawtext=fontfile={font}:textfile={overlay_path}:expansion=none:"
            "fontcolor=white:fontsize=64:x=(w-text_w)/2:y=(h-text_h)/2:"
            "line_spacing=24:box=1:boxcolor=black@0.30:boxborderw=42,"
            f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0, length-0.35)}:d=0.35"
        )
        run([
            "ffmpeg", "-y", "-f", "lavfi", "-i",
            f"color=c={color}:s={width}x{height}:r=30:d={length}",
            "-i", str(voice_path), "-vf", vf, "-af",
            f"apad,atrim=0:{length},afade=t=in:st=0:d=0.15,afade=t=out:st={max(0, length-0.2)}:d=0.2",
            "-t", str(length), "-c:v", "libx264", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            str(clip)
        ])
        clips.append(clip)

    if not clips:
        raise ValueError("No valid scenes found")
    concat_file = work / "concat.txt"
    concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in clips), encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", "-movflags", "+faststart", str(output)])
    if not output.is_file() or output.stat().st_size < 1000:
        raise RuntimeError("FFmpeg did not produce a valid video")


def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/reel.mp4")
    try:
        render(os.environ.get("ISSUE_BODY", ""), output)
    except Exception as exc:
        print(f"Render failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
