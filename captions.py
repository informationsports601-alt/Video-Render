"""Create readable timed subtitle chunks for generated narration.

Timing is estimated from the narration duration; exact phoneme/word alignment
requires a dedicated forced-alignment service.
"""
import re
import subprocess
from pathlib import Path


def media_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True)
    return max(0.1, float(result.stdout.strip()))


def _stamp(seconds):
    ms = int(max(0, seconds) * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def make_srt(text, audio_path, output_path, words_per_caption=5):
    words = re.findall(r"\S+", text.strip())
    if not words:
        raise ValueError("Caption text is empty")
    duration = media_duration(audio_path)
    groups = [words[i:i + words_per_caption] for i in range(0, len(words), words_per_caption)]
    weights = [max(1, sum(len(w) for w in group)) for group in groups]
    total = sum(weights)
    cursor = 0.0
    entries = []
    for index, (group, weight) in enumerate(zip(groups, weights), 1):
        end = duration if index == len(groups) else cursor + duration * weight / total
        entries.append(f"{index}\n{_stamp(cursor)} --> {_stamp(end)}\n{' '.join(group)}\n")
        cursor = end
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(entries), encoding="utf-8")
    return str(target)
