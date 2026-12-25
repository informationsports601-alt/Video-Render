"""Optional Runway Dev text-to-video adapter.

Requires RUNWAYML_API_SECRET and a Runway Dev account with available credits.
Generation is billable according to the selected model/workspace.
"""
import os
from pathlib import Path
import requests


def generate_text_video(prompt, output="outputs/ai_clip.mp4", model="seedance2_5",
                        ratio="720:1280", duration=5):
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
            prompt_text=prompt,
            ratio=ratio,
            duration=int(duration),
        ).wait_for_task_output()
    except TaskFailedError as exc:
        raise RuntimeError(f"Runway video task failed: {exc.task_details}") from exc

    outputs = getattr(task, "output", None) or []
    if not outputs:
        raise RuntimeError("Runway task completed but returned no output video URL")
    url = outputs[0]
    response = requests.get(url, stream=True, timeout=120)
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
