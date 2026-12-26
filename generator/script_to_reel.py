import subprocess
from pathlib import Path

from .voice_generator import generate_voice


def script_to_reel(script: str, output: str, size: str = "9:16",
                   language: str = "bn") -> str:
    # Treat long/multiline input as script text, not as a filesystem path.
    # Path.is_file() can raise OSError (ENAMETOOLONG) for natural-language scripts.
    text = script
    if "\\n" not in script and len(script) < 240:
        script_path = Path(script)
        try:
            if script_path.is_file():
                text = script_path.read_text(encoding="utf-8")
        except OSError:
            # A value that is not a valid path is still valid inline script text.
            text = script
    if not text.strip():
        raise ValueError("script cannot be empty")

    temp_dir = Path(output).parent / ".video-render-temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    voice = temp_dir / "voice.mp3"
    generate_voice(text, str(voice), language)

    dimensions = {"9:16": "1080x1920", "16:9": "1920x1080", "1:1": "1080x1080"}
    if size not in dimensions:
        raise ValueError("size must be 9:16, 16:9, or 1:1")

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    escaped = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    font_candidates = (
        "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    font = next((candidate for candidate in font_candidates if Path(candidate).exists()),
                font_candidates[-1])
    command = [
        "ffmpeg", "-y", "-i", str(voice),
        "-f", "lavfi", "-i", f"color=c=#202124:s={dimensions[size]}:r=30",
        "-filter_complex",
        f"[1:v]drawtext=fontfile={font}:text='{escaped}':fontcolor=white:"
        "fontsize=58:x=(w-text_w)/2:y=(h-text_h)/2:box=1:"
        "boxcolor=black@0.35:boxborderw=30[v]",
        "-map", "[v]", "-map", "0:a", "-shortest",
        "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    subprocess.run(command, check=True)
    voice.unlink(missing_ok=True)
    return str(output_path)
