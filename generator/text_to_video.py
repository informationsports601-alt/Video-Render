import subprocess
from pathlib import Path


def text_to_video(text: str, output: str, duration: int = 5, size: str = "9:16",
                  background: str = "#202124", language: str = "en") -> str:
    dimensions = {
        "9:16": "1080x1920",
        "16:9": "1920x1080",
        "1:1": "1080x1080",
    }
    if size not in dimensions:
        raise ValueError("size must be 9:16, 16:9, or 1:1")

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    escaped = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if language == "bn":
        font_candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
            font,
        ]
        font = next((candidate for candidate in font_candidates if Path(candidate).exists()), font)

    command = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"color=c={background}:s={dimensions[size]}:r=30:d={duration}",
        "-vf", (
            f"drawtext=fontfile={font}:text='{escaped}':"
            "fontcolor=white:fontsize=72:x=(w-text_w)/2:y=(h-text_h)/2:"
            "box=1:boxcolor=black@0.35:boxborderw=40"
        ),
        "-c:v", "libx264", "-t", str(duration), "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    subprocess.run(command, check=True)
    return str(output_path)
