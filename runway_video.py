"""Optional Runway Dev text-to-video adapters.

Requires RUNWAYML_API_SECRET and a Runway Dev account with available credits.
Each generated clip is billable. This module never runs unless explicitly requested.
"""
import os
import re
import subprocess
from pathlib import Path
import requests


def _generate_task(prompt, model, ratio, duration):
    key = os.getenv("RUNWAYML_API_SECRET")
    if not key:
        raise RuntimeError("Set RUNWAYML_API_SECRET. Runway generation may consume paid credits.")
    try:
        from runwayml import RunwayML, TaskFailedError
    except ImportError as exc:
        raise RuntimeError("Install the optional runwayml package: pip install runwayml") from exc

    client = RunwayML()
    try:
        task = client.text_to_video.create(
            model=model,
            prompt_text=prompt[:1000],
            ratio=ratio,
            duration=int(duration),
        ).wait_for_task_output()
    except TaskFailedError as exc:
        raise RuntimeError(f"Runway video task failed: {exc.task_details}") from exc
    outputs = getattr(task, "output", None) or []
    if not outputs:
        raise RuntimeError("Runway task completed but returned no output video URL")
    return outputs[0]


def _download(url, output):
    response = requests.get(url, stream=True, timeout=180)
    response.raise_for_status()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as handle:
        for chunk in response.iter_content(1024 * 1024):
            if chunk:
                handle.write(chunk)
    if not target.exists() or target.stat().st_size == 0:
        raise RuntimeError("Runway output download was empty")
    return str(target)


def generate_text_video(prompt, output="outputs/ai_clip.mp4", model="seedance2_5",
                        ratio="720:1280", duration=5):
    """Generate one AI video clip."""
    url = _generate_task(prompt, model, ratio, duration)
    return _download(url, output)


def split_into_scenes(script, max_scenes=6):
    """Split a script into short scene prompts using sentence boundaries."""
    scenes = [part.strip() for part in re.split(r"(?<=[.!?।])\s+|\n+", script) if part.strip()]
    if len(scenes) <= max_scenes:
        return scenes or [script.strip()]
    # Merge adjacent sentences into a bounded number of contiguous scene groups.
    groups = []
    for index in range(max_scenes):
        start = round(index * len(scenes) / max_scenes)
        end = round((index + 1) * len(scenes) / max_scenes)
        groups.append(" ".join(scenes[start:end]))
    return groups


def generate_storyboard_video(script, output="outputs/ai_storyboard.mp4",
                              model="seedance2_5", ratio="720:1280",
                              seconds_per_scene=5, max_scenes=6):
    """Generate one paid clip per script scene and join clips in order."""
    if not 1 <= int(max_scenes) <= 8:
        raise ValueError("max_scenes must be between 1 and 8 to prevent accidental excessive API charges")
    if not 2 <= int(seconds_per_scene) <= 10:
        raise ValueError("seconds_per_scene must be between 2 and 10")
    scenes = split_into_scenes(script, max_scenes=max_scenes)
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    clip_paths = []
    for index, scene in enumerate(scenes, 1):
        prompt = (
            "Create a cinematic, realistic travel-film shot. Keep a consistent "
            "visual language, natural lighting, smooth camera movement and realistic details. "
            f"Scene {index} of {len(scenes)}: {scene}"
        )
        clip = target.with_name(f"{target.stem}_scene_{index:02d}.mp4")
        url = _generate_task(prompt, model, ratio, seconds_per_scene)
        clip_paths.append(Path(_download(url, clip)))

    manifest = target.with_suffix(".concat.txt")
    manifest.write_text(
        "".join(f"file '{clip.resolve().as_posix()}'\n" for clip in clip_paths),
        encoding="utf-8",
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(manifest), "-c:v", "libx264", "-preset", "medium",
        "-crf", "19", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
        str(target),
    ], check=True)
    if not target.exists() or target.stat().st_size == 0:
        raise RuntimeError("Runway storyboard assembly produced no video")
    return str(target)
