import asyncio
import math
import os
import struct
import wave
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import requests
import edge_tts

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
SCENE_RE = re.compile(r"^\s*(\d+)\s*[–-]\s*(\d+)\s*sec\s*\|\s*(.+)$", re.I)

def run(args):
    subprocess.run(args, check=True)

def parse(body):
    settings = {"language": "bn", "size": "9:16", "duration": "15"}
    for line in body.splitlines():
        m = re.fullmatch(r"\s*(language|size|duration)\s*:\s*(.*?)\s*", line, re.I)
        if m:
            settings[m.group(1).lower()] = m.group(2)
    language = settings["language"].lower()
    if language not in ("bn", "en"):
        raise ValueError("language must be bn or en")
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
                ("voice", r"Voiceover\s*:\s*(.*)"),
                ("overlay", r"Overlay\s*:\s*(.*)"),
                ("footage", r"Footage\s*:\s*(.*)"),
            ):
                found = re.search(pattern, line, re.I)
                if found:
                    current[key] = found.group(1).strip().strip('“”"')
    if current:
        scenes.append(current)
    scenes = [s for s in scenes if s["end"] > s["start"] and (s["voice"] or s["overlay"])]
    if not scenes:
        raise ValueError("No scenes found. Add timed scenes with Voiceover and Overlay lines.")
    return scenes, duration, settings["size"], language

def footage_query(scene):
    if scene["footage"]:
        return scene["footage"]
    text = (scene["title"] + " " + scene["overlay"] + " " + scene["voice"]).lower()
    # Destination-aware queries keep travel footage aligned with each narrated scene.
    if any(w in text for w in ("switzerland", "swiss", "সুইজারল্যান্ড", "alps", "জুরিখ", "লুসার্ন")):
        return "Switzerland Swiss Alps scenic train lake mountain village travel"
    if any(w in text for w in ("italy", "ইতালি", "rome", "রোম", "venice", "ভেনিস", "colosseum")):
        return "Italy Rome Venice Colosseum scenic travel"
    if any(w in text for w in ("france", "ফ্রান্স", "paris", "প্যারিস", "eiffel")):
        return "France Paris Eiffel Tower Seine travel"
    if any(w in text for w in ("europe", "ইউরোপ")):
        return "Europe iconic travel city scenic landscape"
    if any(w in text for w in ("phuket", "সমুদ্র", "সৈকত", "beach", "নীল")):
        return "Phuket Thailand tropical beach aerial turquoise sea"
    if any(w in text for w in ("bangkok", "ব্যাংকক", "city", "শহর")):
        return "Bangkok Thailand skyline street city aerial"
    return "Europe scenic travel destination city landscape"

def get_pixabay_video(query, api_key, target):
    response = requests.get("https://pixabay.com/api/videos/",
        params={"key": api_key, "q": query, "per_page": 20, "safesearch": "true"}, timeout=45)
    response.raise_for_status()
    hits = response.json().get("hits", [])
    if not hits:
        raise RuntimeError(f"No Pixabay video found for: {query}")
    def quality(hit):
        return max((v.get("width", 0) * v.get("height", 0) for v in hit.get("videos", {}).values()), default=0)
    hits.sort(key=quality, reverse=True)
    videos = hits[0].get("videos", {})
    chosen = videos.get("large") or videos.get("medium") or videos.get("small")
    if not chosen or not chosen.get("url"):
        raise RuntimeError("Pixabay returned no downloadable MP4")
    media = requests.get(chosen["url"], timeout=120)
    media.raise_for_status()
    target.write_bytes(media.content)
    if target.stat().st_size < 10000:
        raise RuntimeError("Downloaded Pixabay clip is unexpectedly small")

def get_commons_video(query, target):
    response = requests.get("https://commons.wikimedia.org/w/api.php",
        params={"action": "query", "format": "json", "generator": "search",
                "gsrnamespace": 6, "gsrsearch": f"filetype:video {query}",
                "gsrlimit": 20, "prop": "imageinfo", "iiprop": "url"},
        headers={"User-Agent": "VideoRenderBot/1.0 (GitHub Actions renderer)"}, timeout=45)
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {})
    candidates = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        url = info.get("url", "")
        if url.lower().split("?")[0].endswith((".mp4", ".webm", ".ogv")):
            candidates.append((page.get("title", ""), url))
    if not candidates:
        raise RuntimeError(f"No Commons video found for: {query}")
    title, url = candidates[0]
    print(f"Using Wikimedia Commons video: {title}")
    media = requests.get(url, headers={"User-Agent": "VideoRenderBot/1.0"}, timeout=120)
    media.raise_for_status()
    target.write_bytes(media.content)
    if target.stat().st_size < 10000:
        raise RuntimeError("Downloaded stock clip is unexpectedly small")

async def make_voice(text, output, language):
    voice = "en-US-JennyNeural" if language == "en" else "bn-BD-NabanitaNeural"
    await edge_tts.Communicate(text, voice, rate="+0%", volume="+0%").save(str(output))

def find_overlay_font(language):
    if language == "en":
        found = subprocess.run(["bash", "-lc", "fc-match -f '%{file}' 'DejaVu Sans'"],
                               capture_output=True, text=True, check=True).stdout.strip()
        if found and Path(found).exists():
            return found
        raise RuntimeError("DejaVu Sans font not found.")
    paths = ["/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
             "/usr/share/fonts/truetype/noto/NotoSansBengaliUI-Regular.ttf",
             "/usr/share/fonts/opentype/noto/NotoSansBengali-Regular.ttf"]
    for path in paths:
        if Path(path).exists():
            return path
    found = subprocess.run(["bash", "-lc", "fc-match -f '%{file}' 'Noto Sans Bengali'"],
                           capture_output=True, text=True, check=True).stdout.strip()
    if found and Path(found).exists():
        return found
    raise RuntimeError("Bengali font not found. Install fonts-noto-core before rendering.")

def create_background_music(path, duration):
    sample_rate = 22050
    chords = [(261.63, 329.63, 392.00), (220.00, 261.63, 329.63),
              (174.61, 220.00, 261.63), (196.00, 246.94, 293.66)]
    frames = int(sample_rate * duration)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(sample_rate)
        chunk = bytearray()
        for i in range(frames):
            t = i / sample_rate
            chord = chords[int(t // 4) % len(chords)]
            envelope = min(1.0, t / 1.8) * min(1.0, max(0.0, (duration - t) / 2.0))
            sample = sum(math.sin(2 * math.pi * f * t) * (0.035 / (j + 1)) +
                         math.sin(2 * math.pi * (f * 2) * t) * (0.008 / (j + 1))
                         for j, f in enumerate(chord))
            melody = (523.25, 587.33, 659.25, 587.33)[int(t * 1.5) % 4]
            sample += math.sin(2 * math.pi * melody * t) * 0.012
            chunk.extend(struct.pack("<h", int(max(-1.0, min(1.0, sample * envelope)) * 32767)))
            if len(chunk) >= 65536:
                audio.writeframesraw(chunk); chunk.clear()
        if chunk: audio.writeframesraw(chunk)

def create_transition_sfx(path, scenes, duration):
    """Create soft cinematic whoosh/chime accents at scene changes; no external assets."""
    sample_rate = 22050
    frames = int(sample_rate * duration)
    events = [max(0.0, float(scene["start"])) for scene in scenes[1:]]
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        chunk = bytearray()
        for i in range(frames):
            t = i / sample_rate
            value = 0.0
            for event in events:
                rel = t - event
                if 0.0 <= rel < 0.75:
                    env = math.sin(math.pi * rel / 0.75) ** 2
                    sweep = 420.0 + 900.0 * rel
                    value += env * (0.055 * math.sin(2 * math.pi * sweep * rel)
                                    + 0.018 * math.sin(2 * math.pi * 880.0 * rel))
            chunk.extend(struct.pack("<h", int(max(-1.0, min(1.0, value)) * 32767)))
            if len(chunk) >= 65536:
                audio.writeframesraw(chunk)
                chunk.clear()
        if chunk:
            audio.writeframesraw(chunk)

def render(body, output):
    scenes, total, size, language = parse(body)
    width, height = SIZES[size]
    work = output.parent / "render-work"
    work.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, scene in enumerate(scenes):
        start, end = max(0, scene["start"]), min(total, scene["end"])
        length = end - start
        if length <= 0: continue
        stock, voice = work / f"stock-{i}.mp4", work / f"voice-{i}.mp3"
        overlay, clip = work / f"overlay-{i}.txt", work / f"scene-{i}.mp4"
        query = footage_query(scene)
        print(f"Searching free footage for scene {i+1}: {query}")
        pixabay_key = os.environ.get("PIXABAY_API_KEY", "").strip()
        if pixabay_key:
            try:
                get_pixabay_video(query, pixabay_key, stock); print("Stock source: Pixabay")
            except Exception as exc:
                print(f"Pixabay unavailable ({exc}); trying Wikimedia Commons")
                get_commons_video(query, stock)
        else:
            get_commons_video(query, stock)
        asyncio.run(make_voice(scene["voice"] or scene["overlay"], voice, language))
        overlay_text = scene["overlay"] or scene["title"]
        overlay.write_text("\n".join(textwrap.wrap(overlay_text, width=22 if size == "9:16" else 34)), encoding="utf-8")
        # Banglish overlays use Latin glyphs; use DejaVu Sans even when narration is Bengali.
        overlay_font_language = language if re.search(r"[\\u0980-\\u09FF]", overlay_text) else "en"
        font = find_overlay_font(overlay_font_language)
        animation = i % 3
        if animation == 0:
            title_motion = "x=(w-text_w)/2:y=h*0.70-text_h/2+if(lt(t\\,0.55)\\,(1-t/0.55)*90\\,0):alpha=min(1\\,t/0.45)"
        elif animation == 1:
            title_motion = "x=(w-text_w)/2:y=h*0.70-text_h/2+if(lt(t\\,0.40)\\,(1-t/0.40)*28\\,0):alpha=min(1\\,t/0.30)"
        else:
            title_motion = "x=(w-text_w)/2+if(lt(t\\,0.50)\\,(1-t/0.50)*w*0.16\\,0):y=h*0.70-text_h/2:alpha=min(1\\,t/0.40)"
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
              f"crop={width}:{height},setsar=1,"
              f"drawtext=fontfile='{font}':textfile='{overlay}':expansion=none:"
              f"fontcolor=white:fontsize=64:{title_motion}:"
              "line_spacing=22:box=1:boxcolor=black@0.48:boxborderw=34,"
              f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0, length-0.35)}:d=0.35")
        run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(stock), "-i", str(voice),
             "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-af",
             f"apad,atrim=0:{length},loudnorm=I=-16:TP=-1.5:LRA=11", "-t", str(length),
             "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", str(clip)])
        clips.append(clip)
    if not clips: raise RuntimeError("No valid scenes were rendered.")
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in clips), encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    music = work / "original-ambient-music.wav"
    sfx = work / "cinematic-transition-sfx.wav"
    create_background_music(music, total)
    create_transition_sfx(sfx, scenes, total)
    assembled = work / "assembled-no-music.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c", "copy", "-movflags", "+faststart", str(assembled)])
    # Keep narration dominant; duck the generated music and add restrained transition accents.
    run(["ffmpeg", "-y", "-i", str(assembled), "-i", str(music), "-i", str(sfx),
         "-filter_complex",
         "[0:a]volume=1.0[narration];[1:a]volume=0.16[music];"
         "[2:a]volume=0.42[sfx];"
         "[narration][music][sfx]amix=inputs=3:duration=first:dropout_transition=2,"
         "alimiter=limit=0.95[a]",
         "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(output)])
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
