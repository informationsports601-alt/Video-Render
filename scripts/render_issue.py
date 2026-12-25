import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path


SIZES = {
    "9:16": (1080, 1920, 27),
    "16:9": (1920, 1080, 48),
    "1:1": (1080, 1080, 27),
}


def parse_issue_body(body: str) -> tuple[str, str, int, str]:
    settings = {"language": "bn", "size": "9:16", "duration": "10"}
    script_lines = []
    for line in body.splitlines():
        match = re.fullmatch(r"\s*(language|size|duration)\s*:\s*(.*?)\s*", line, re.I)
        if match:
            settings[match.group(1).lower()] = match.group(2)
        else:
            script_lines.append(line)

    script = "\n".join(script_lines).strip()
    if not script:
        raise ValueError("Add the script to the issue body before requesting a render.")
    if len(script) > 4000:
        raise ValueError("The script must be 4000 characters or fewer.")

    language = settings["language"].lower()
    if language not in {"bn", "en"}:
        raise ValueError("language must be bn or en.")

    size = settings["size"]
    if size not in SIZES:
        raise ValueError("size must be 9:16, 16:9, or 1:1.")

    try:
        duration = int(settings["duration"])
    except ValueError as exc:
        raise ValueError("duration must be a whole number of seconds.") from exc
    if not 1 <= duration <= 60:
        raise ValueError("duration must be between 1 and 60 seconds.")

    return script, language, duration, size


def render(script: str, language: str, duration: int, size: str, output: Path) -> None:
    width, height, line_width = SIZES[size]
    wrapped_script = "\n".join(
        textwrap.fill(paragraph, width=line_width, break_long_words=True)
        for paragraph in script.splitlines()
    )
    text_file = output.with_suffix(".txt")
    text_file.parent.mkdir(parents=True, exist_ok=True)
    text_file.write_text(wrapped_script, encoding="utf-8")

    bengali_font = Path("/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf")
    english_font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    font = bengali_font if language == "bn" and bengali_font.exists() else english_font
    if not font.exists():
        raise FileNotFoundError("No compatible font is installed.")

    output.parent.mkdir(parents=True, exist_ok=True)
    draw_text = (
        f"drawtext=fontfile={font}:textfile={text_file}:expansion=none:"
        "fontcolor=white:fontsize=58:x=(w-text_w)/2:y=(h-text_h)/2:"
        "box=1:boxcolor=black@0.35:boxborderw=40"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i",
            f"color=c=#202124:s={width}x{height}:r=30:d={duration}",
            "-vf", draw_text, "-c:v", "libx264", "-t", str(duration),
            "-pix_fmt", "yuv420p", str(output),
        ],
        check=True,
    )
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("FFmpeg did not produce a video file.")


def main() -> None:
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/issue-render.mp4")
    try:
        script, language, duration, size = parse_issue_body(
            os.environ.get("ISSUE_BODY", "")
        )
        render(script, language, duration, size, output)
    except (OSError, ValueError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"Render failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
