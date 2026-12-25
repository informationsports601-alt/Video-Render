"""Pexels stock search/download and automatic scene montage."""
import os
import re
import subprocess
from pathlib import Path
import requests

API = "https://api.pexels.com/videos/search"


def download_stock(query, output_dir="assets/stock", per_page=3, orientation="portrait"):
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("Set PEXELS_API_KEY to use Pexels; local animation works without it.")
    response = requests.get(API, headers={"Authorization": key},
                            params={"query": query, "per_page": per_page, "orientation": orientation},
                            timeout=30)
    response.raise_for_status()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    saved = []
    for video in response.json().get("videos", []):
        variants = sorted(video.get("video_files", []),
                          key=lambda f: (f.get("height", 0), f.get("width", 0)), reverse=True)
        if not variants or not variants[0].get("link"):
            continue
        target = out / f"pexels_{video['id']}.mp4"
        if not target.exists():
            with requests.get(variants[0]["link"], stream=True, timeout=90) as r:
                r.raise_for_status()
                with target.open("wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        if chunk:
                            f.write(chunk)
        saved.append(str(target))
    return saved


def _scene_queries(script):
    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", script) if p.strip()]
    return parts[:8] or [script]


def build_stock_montage(script, output="outputs/stock_montage.mp4", aspect="9:16", seconds_per_scene=4):
    queries = _scene_queries(script)
    clips_dir = Path("assets/stock")
    clips_dir.mkdir(parents=True, exist_ok=True)
    downloaded = []
    orientation = {"9:16": "portrait", "16:9": "landscape", "1:1": "square"}.get(aspect)
    if orientation is None:
        raise ValueError("Unsupported aspect ratio")
    for query in queries:
        words = re.findall(r"[\w\u0980-\u09FF]+", query)
        downloaded.extend(download_stock(" ".join(words[:7]) or query[:80], str(clips_dir), 2, orientation))
    downloaded = list(dict.fromkeys(downloaded))
    if not downloaded:
        return None
    dimensions = {"9:16": "1080:1920", "16:9": "1920:1080", "1:1": "1080:1080"}
    if aspect not in dimensions:
        raise ValueError("Unsupported aspect ratio")
    w, h = dimensions[aspect].split(":")
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    prepared = []
    for index, source in enumerate(downloaded[:len(queries)]):
        target = out.with_name(f"{out.stem}_{index:02d}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", source, "-t", str(seconds_per_scene),
                        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30",
                        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                        "-pix_fmt", "yuv420p", str(target)], check=True)
        prepared.append(target)
    listing = out.with_suffix(".concat.txt")
    listing.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in prepared), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    return str(out)
