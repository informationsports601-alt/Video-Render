"""Stock footage providers: Pexels/Pixabay APIs and local Coverr/Mixkit clips.

Pexels and Pixabay require their respective free API keys. Coverr and Mixkit
remain local-file providers: download clips from their official sites, review
the license, then place MP4s in the matching folder.
"""
import json
import os
import re
import hashlib
import subprocess
from pathlib import Path

import requests

PIXABAY_VIDEO_API = "https://pixabay.com/api/videos/"
PEXELS_VIDEO_API = "https://api.pexels.com/videos/search"
LOCAL_DIRS = {
    "coverr": Path("assets/stock/coverr"),
    "mixkit": Path("assets/stock/mixkit"),
    "local": Path("assets/stock/local"),
}


def probe_video(path):
    """Return {width, height, duration} for a file with a readable video stream, else None."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
        stream = data["streams"][0]
        duration = float((data.get("format") or {}).get("duration") or 0)
        width, height = int(stream["width"]), int(stream["height"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    if width <= 0 or height <= 0 or duration <= 0:
        return None
    return {"width": width, "height": height, "duration": duration}


def _download(url, target, timeout=120):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and probe_video(target):
        return str(target)
    temporary = target.with_suffix(target.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=timeout) as response:
            response.raise_for_status()
            with temporary.open("wb") as file:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        file.write(chunk)
        if not probe_video(temporary):
            raise RuntimeError(f"Downloaded file is not a valid video: {url}")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return str(target)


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
    manifest = []
    for hit in response.json().get("hits", []):
        variants = sorted(
            (v for v in hit.get("videos", {}).values() if v.get("url")),
            key=lambda v: (v.get("height", 0), v.get("width", 0)),
            reverse=True,
        )
        if not variants:
            continue
        target = out / f"pixabay_{hit.get('id', len(saved))}.mp4"
        try:
            saved.append(_download(variants[0]["url"], target))
        except (requests.RequestException, RuntimeError) as exc:
            print(f"Skipping Pixabay clip {hit.get('id')}: {exc}")
            continue
        user = hit.get("user") or ""
        manifest.append({"provider": "Pixabay", "id": hit.get("id"),
                         "page_url": hit.get("pageURL"), "tags": hit.get("tags", ""),
                         "creator": user if isinstance(user, str) else user.get("name", ""),
                         "license": "Pixabay Content License",
                         "license_url": "https://pixabay.com/service/license-summary/",
                         "file": str(target)})
    _write_manifest(out, manifest)
    return saved


def search_pexels_videos(query, output_dir="assets/stock/pexels", per_page=5,
                         orientation="portrait"):
    """Search and download Pexels videos. Requires PEXELS_API_KEY.

    Pexels accepts portrait, landscape, or square orientation. Downloaded
    assets are accompanied by a source manifest for attribution/license review.
    """
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("Set PEXELS_API_KEY to use Pexels video search.")
    response = requests.get(
        PEXELS_VIDEO_API,
        headers={"Authorization": key},
        params={"query": query, "per_page": max(1, min(int(per_page), 80)),
                "orientation": orientation},
        timeout=30,
    )
    response.raise_for_status()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    saved, manifest = [], []
    for video in response.json().get("videos", []):
        files = [item for item in video.get("video_files", [])
                 if item.get("link") and item.get("file_type") == "video/mp4"]
        if not files:
            continue
        # Prefer the largest practical MP4 while avoiding an unnecessarily tiny preview.
        files.sort(key=lambda item: (
            item.get("width", 0) * item.get("height", 0),
            item.get("width", 0)), reverse=True)
        video_id = video.get("id", len(saved))
        target = out / f"pexels_{video_id}.mp4"
        try:
            saved.append(_download(files[0]["link"], target))
        except (requests.RequestException, RuntimeError) as exc:
            print(f"Skipping Pexels clip {video_id}: {exc}")
            continue
        user = video.get("user") or {}
        manifest.append({
            "provider": "Pexels", "id": video_id,
            "page_url": video.get("url"), "creator": user.get("name"),
            "creator_url": user.get("url"), "file": str(target),
            "duration_seconds": video.get("duration"),
            "license": "Pexels License",
            "license_url": "https://www.pexels.com/license/",
        })
    _write_manifest(out, manifest)
    return saved


def _write_manifest(folder, entries):
    path = Path(folder) / "sources.json"
    existing = []
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing = []
    known = {(item.get("provider"), item.get("id")) for item in existing}
    existing.extend(item for item in entries
                    if (item.get("provider"), item.get("id")) not in known)
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")


def _direct_url_clips(output_dir="assets/stock/direct"):
    """Download explicitly supplied direct MP4 URLs from STOCK_VIDEO_URLS."""
    raw = os.getenv("STOCK_VIDEO_URLS", "")
    urls = [item.strip() for item in re.split(r"[\n,]+", raw) if item.strip()]
    saved = []
    for url in urls:
        if not url.lower().startswith(("https://", "http://")):
            print(f"Skipping non-HTTP stock URL: {url}")
            continue
        name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16] + ".mp4"
        try:
            saved.append(_download(url, Path(output_dir) / name))
        except (requests.RequestException, RuntimeError) as exc:
            print(f"Skipping direct stock URL {url}: {exc}")
    return saved


def _local_clips(provider):
    if provider == "local":
        folders = [LOCAL_DIRS["coverr"], LOCAL_DIRS["mixkit"], LOCAL_DIRS["local"]]
    elif provider in ("coverr", "mixkit"):
        folders = [LOCAL_DIRS[provider]]
    else:
        raise ValueError(f"Unsupported stock provider: {provider}")
    clips = []
    for folder in folders:
        if folder.exists():
            clips.extend(str(p) for p in sorted(folder.rglob("*.mp4")))
    return clips


def build_alternative_stock_montage(script, output="outputs/stock_montage.mp4",
                                    aspect="9:16", provider="pixabay",
                                    seconds_per_scene=4):
    """Build a montage from API downloads or manually downloaded local clips."""
    orientations = {"9:16": "portrait", "16:9": "landscape", "1:1": "square"}
    dimensions = {"9:16": "1080:1920", "16:9": "1920:1080", "1:1": "1080:1080"}
    if aspect not in dimensions:
        raise ValueError("Unsupported aspect ratio")
    if provider == "auto":
        # Try every configured source without changing explicit provider behavior.
        failures = []
        for candidate in ("pexels", "pixabay", "coverr", "mixkit", "local", "direct"):
            try:
                result = build_alternative_stock_montage(
                    script, output, aspect, provider=candidate,
                    seconds_per_scene=seconds_per_scene)
                if result:
                    print(f"Auto stock selected provider: {candidate}")
                    return result
            except Exception as exc:
                failures.append(f"{candidate}: {exc}")
                print(f"Auto stock provider {candidate} unavailable: {exc}")
        if failures:
            print("No stock provider succeeded; falling back to animated graphics.")
        return None
    if provider == "direct":
        clips = _direct_url_clips()
    elif provider in ("pixabay", "pexels"):
        queries = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", script) if p.strip()][:8]
        if not queries:
            queries = [script]
        clips = []
        searcher = search_pixabay_videos if provider == "pixabay" else search_pexels_videos
        for query in queries:
            words = re.findall(r"[\w\u0980-\u09FF]+", query)
            clips.extend(searcher(" ".join(words[:7]) or query[:80],
                                  orientation="vertical" if provider == "pixabay" and aspect == "9:16"
                                  else "horizontal" if provider == "pixabay" and aspect == "16:9"
                                  else "all" if provider == "pixabay"
                                  else orientations[aspect]))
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
        "".join(f"file '{p.resolve().as_posix()}'\n" for p in prepared),
        encoding="utf-8",
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(out),
    ], check=True)
    return str(out)
