"""Alternative stock sources: Pixabay API and locally downloaded Coverr/Mixkit clips.

Coverr and Mixkit are intentionally local-file providers: they do not expose a
public stock-search API in this project. Download clips manually from their
official sites, review the license, then place MP4s in the matching folder.
"""
import os
import re
import subprocess
from pathlib import Path

import requests

PIXABAY_VIDEO_API = "https://pixabay.com/api/videos/"
LOCAL_DIRS = {
    "coverr": Path("assets/stock/coverr"),
    "mixkit": Path("assets/stock/mixkit"),
}


def search_pixabay_videos(query, output_dir="assets/stock/pixabay", per_page=5,
                          orientation="vertical"):
    """Search and download Pixabay videos. Requires PIXABAY_API_KEY."""
    key = os.getenv("PIXABAY_API_KEY")
    if not key:
        raise RuntimeError("Set PIXABAY_API_KEY to use Pixabay video search.")
    response = requests.get(
        PIXABAY_VIDEO_API,
        params={"key": key, "q": query, "per_page": per_page,
                "orientation": orientation, "safesearch": "true"},
        timeout=30,
    )
    response.raise_for_status()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    saved = []
    for hit in response.json().get("hits", []):
        videos = hit.get("videos", {})
        variants = sorted(
            (v for v in videos.values() if v.get("url")),
            key=lambda v: (v.get("height", 0), v.get("width", 0)),
            reverse=True,
        )
        if not variants:
            continue
        target = out / f"pixabay_{hit.get('id', len(saved))}.mp4"
        if not target.exists():
            with requests.get(variants[0]["url"], stream=True, timeout=90) as download:
                download.raise_for_status()
                with target.open("wb") as file:
                    for chunk in download.iter_content(1024 * 1024):
                        if chunk:
                            file.write(chunk)
        saved.append(str(target))
    return saved


def _local_clips(provider):
    if provider == "local":
        folders = list(LOCAL_DIRS.values())
    elif provider in LOCAL_DIRS:
        folders = [LOCAL_DIRS[provider]]
    else:
        raise ValueError(f"Unsupported stock provider: {provider}")
    clips = []
    for folder in folders:
        if folder.exists():
            clips.extend(str(p) for p in sorted(folder.glob("*.mp4")))
    return clips


def build_alternative_stock_montage(script, output="outputs/stock_montage.mp4",
                                    aspect="9:16", provider="pixabay",
                                    seconds_per_scene=4):
    """Build a montage from Pixabay downloads or manually downloaded local clips."""
    orientation = {"9:16": "vertical", "16:9": "horizontal", "1:1": "all"}.get(aspect)
    dimensions = {"9:16": "1080:1920", "16:9": "1920:1080", "1:1": "1080:1080"}
    if aspect not in dimensions:
        raise ValueError("Unsupported aspect ratio")
    if provider == "pixabay":
        queries = [p.strip() for p in re.split(r"(?<=[.!?।])\\s+", script) if p.strip()][:8]
        if not queries:
            queries = [script]
        clips = []
        for query in queries:
            words = re.findall(r"[\\w\\u0980-\\u09FF]+", query)
            clips.extend(search_pixabay_videos(
                " ".join(words[:7]) or query[:80], orientation=orientation
            ))
    else:
        clips = _local_clips(provider)
    clips = list(dict.fromkeys(clips))
    if not clips:
        return None

    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    w, h = dimensions[aspect].split(":")
    prepared = []
    for index, source in enumerate(clips[:8]):
        target = out.with_name(f"{out.stem}_{index:02d}.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", source,
            "-t", str(seconds_per_scene), "-vf",
            f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", str(target),
        ], check=True)
        prepared.append(target)
    listing = out.with_suffix(".concat.txt")
    listing.write_text(
        "".join(f"file '{p.resolve().as_posix()}'\\n" for p in prepared),
        encoding="utf-8",
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(out),
    ], check=True)
    return str(out)
