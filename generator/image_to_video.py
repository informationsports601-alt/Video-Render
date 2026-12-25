import subprocess
from pathlib import Path


def image_to_video(image: str, output: str, duration: float = 5, size: str = "9:16") -> str:
    dimensions = {"9:16": "1080x1920", "16:9": "1920x1080", "1:1": "1080x1080"}
    if size not in dimensions:
        raise ValueError("size must be 9:16, 16:9, or 1:1")
    if not Path(image).is_file():
        raise FileNotFoundError(image)

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = dimensions[size].split("x")
    command = [
        "ffmpeg", "-y", "-loop", "1", "-i", image,
        "-vf",
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"zoompan=z='min(zoom+0.0015,1.15)':x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':d={int(float(duration) * 30)}:s={width}x{height}:fps=30",
        "-t", str(duration), "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    subprocess.run(command, check=True)
    return str(output_path)
