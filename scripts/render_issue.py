import asyncio
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import requests
import edge_tts

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
SCENE_RE = re.compile(r"^\\s*(\\d+)\\s*[–-]\\s*(\\d+)\\s*sec\\s*\\|\\s*(.+)$", re.I)

def run(args):
    subprocess.run(args, check=True)

def parse(body):
    settings = {"language": "bn", "size": "9:16", "duration": "15"}
    for line in body.splitlines():
        m = re.fullmatch(r"\\s*(language|size|duration)\\s*:\\s*(.*?)\\s*", line, re.I)
        if m:
            settings[m.group(1).lower()] = m.group(2)
    if settings["language"].lower() != "bn":
        raise ValueError("This production preset currently requires language: bn")
    if settings["size"] not in SIZES:
        raise ValueError("size must be 9:16, 16:9, or 1:1")
    duration = int(settings["duration"])
    if not 1 <= duration <= 60:
        raise ValueError("duration must be between 1 and 60 seconds")

    scenes, current = [], None
    for line in body.splitlines():
        m = SCENE_RE.match(line)
        if m:
            if current:
                scenes.append(current)
            current = {"start": int(m.group(1)), "end": int(m.group(2)),
                       "title": m.group(3).strip(), "voice": "", "overlay": "", "footage": ""}
        elif current:
            for key, pattern in (
                ("voice", r"Voiceover\\s*:\\s*(.*)"),
                ("overlay", r"Overlay\\s*:\\s*(.*)"),
                ("footage", r"Footage\\s*:\\s*(.*)"),
            ):
                found = re.search(pattern, line, re.I)
                if found:
                    current[key] = found.group(1).strip().strip('“”"')
    if current:
        scenes.append(current)
    scenes = [s for s in scenes if s["end"] > s["start"] and (s["voice"] or s["overlay"])]
    if not scenes:
        raise ValueError("No scenes found. Add timed scenes with Voiceover and Overlay lines.")
    return scenes, duration, settings["size"]

def footage_query(scene):
    if scene["footage"]:
        return scene["footage"]
    text = (scene["title"] + " " + scene["overlay"] + " " + scene["voice"]).lower()
    if any(w in text for w in ("phuket", "সমুদ্র", "সৈকত", "beach", "নীল")):
        return "Phuket Thailand tropical beach aerial turquoise sea"
    if any(w in text for w in ("bangkok", "ব্যাংকক", "city", "শহর")):
        return "Bangkok Thailand skyline street city aerial"
    return "Thailand tropical travel resort longtail boat aerial"

def get_pexels_video(query, api_key, target):
    response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": api_key},
        params={"query": query, "per_page": 10, "orientation": "portrait"},
        timeout=45,
    )
    response.raise_for_status()
    videos = response.json().get("videos", [])
    if not videos:
        raise RuntimeError(f"No Pexels stock clip found for: {query}")
    # Prefer portrait HD files; Pexels provides downloadable MP4 file URLs.
    candidates = []
    for video in videos:
        for item in video.get("video_files", []):
            if item.get("file_type") == "video/mp4" and item.get("link"):
                width, height = item.get("width") or 0, item.get("height") or 0
                candidates.append((width * height, item["link"]))
    if not candidates:
        raise RuntimeError(f"Pexels returned no MP4 files for: {query}")
    candidates.sort(reverse=True)
    media = requests.get(candidates[0][1], timeout=90)
    media.raise_for_status()
    target.write_bytes(media.content)
    if target.stat().st_size < 10000:
        raise RuntimeError("Downloaded stock clip is unexpectedly small")

async def make_voice(text, output):
    # Microsoft Edge neural voice: Bengali (Bangladesh), female.
    communicate = edge_tts.Communicate(text, "bn-BD-NabanitaNeural", rate="+0%", volume="+0%")
    await communicate.save(str(output))

def find_bengali_font():
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansBengaliUI-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansBengali-Regular.ttf",
    ]
    for path in paths:
        if Path(path).exists():
            return path
    found = subprocess.run(["bash", "-lc", "fc-match -f '%{file}' 'Noto Sans Bengali'"],
                           capture_output=True, text=True, check=True).stdout.strip()
    if found and Path(found).exists():
        return found
    raise RuntimeError("Bengali font not found. Install fonts-noto-core before rendering.")

def render(body, output):
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GitHub Actions secret PEXELS_API_KEY. Add a Pexels API key in Repo Settings > Secrets and variables > Actions.")
    scenes, total, size = parse(body)
    width, height = SIZES[size]
    work = output.parent / "render-work"
    work.mkdir(parents=True, exist_ok=True)
    font = find_bengali_font()
    clips = []

    for i, scene in enumerate(scenes):
        start, end = max(0, scene["start"]), min(total, scene["end"])
        length = end - start
        if length <= 0:
            continue
        stock = work / f"stock-{i}.mp4"
        voice = work / f"voice-{i}.mp3"
        overlay = work / f"overlay-{i}.txt"
        clip = work / f"scene-{i}.mp4"

        query = footage_query(scene)
        print(f"Downloading stock footage for scene {i+1}: {query}")
        get_pexels_video(query, api_key, stock)
        asyncio.run(make_voice(scene["voice"] or scene["overlay"], voice))
        overlay_text = scene["overlay"] or scene["title"]
        overlay.write_text("\\n".join(textwrap.wrap(overlay_text, width=22 if size == "9:16" else 34)), encoding="utf-8")

        # Scale/crop real stock footage, add subtle motion, timed title and natural female Bangla narration.
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,"
            f"drawtext=fontfile='{font}':textfile='{overlay}':expansion=none:"
            "fontcolor=white:fontsize=64:x=(w-text_w)/2:y=h*0.70-text_h/2:"
            "line_spacing=22:box=1:boxcolor=black@0.48:boxborderw=34,"
            f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0, length-0.35)}:d=0.35"
        )
        run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(stock), "-i", str(voice),
             "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af", f"apad,atrim=0:{length},loudnorm=I=-16:TP=-1.5:LRA=11",
             "-t", str(length), "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", str(clip)])
        clips.append(clip)

    if not clips:
        raise RuntimeError("No valid scenes were rendered.")
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\\n" for p in clips), encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c", "copy", "-movflags", "+faststart", str(output)])
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", str(output)],
                           capture_output=True, text=True, check=True)
    if not output.exists() or output.stat().st_size < 100000 or float(probe.stdout.strip()) < 1:
        raise RuntimeError("Final MP4 validation failed.")

def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/reel.mp4")
    try:
        render(os.environ.get("ISSUE_BODY", ""), output)
    except Exception as exc:
        print(f"RENDER FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

if __name__ == "__main__":
    main()
