"""Brief-to-storyboard planner for the Video Studio.

This is a deterministic creative assistant/template engine, not an LLM or footage
generator. It creates editable shot prompts and a production checklist.
"""
from __future__ import annotations

import re
from typing import Any

PRESETS = {
    "cinematic": {
        "label": "Cinematic story",
        "beats": [
            ("Hook", "Open on the most visually arresting detail; create an unanswered question."),
            ("Establish", "Reveal the location, subject, and atmosphere with a wide establishing shot."),
            ("Build", "Show meaningful action in a medium shot, then a tactile close-up."),
            ("Payoff", "Deliver the emotional or visual payoff; let the strongest image breathe."),
            ("Close", "End on a memorable final frame and a concise call to action if appropriate."),
        ],
    },
    "shohorfly": {
        "label": "ShohorFly travel advertisement",
        "beats": [
            ("Hook", "Lead with the destination's strongest visual and a curiosity-driven travel hook."),
            ("Destination", "Show a recognizable landmark or landscape; identify the destination."),
            ("Experience", "Show an authentic activity, food, culture, or hotel experience."),
            ("Package", "Present only verified inclusions, dates, visa/flight/hotel details, and price supplied by the user."),
            ("CTA", "Close with a clear booking/DM call to action; do not invent contact details."),
        ],
    },
}


def _clean(value: str, limit: int = 1200) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def build_plan(brief: str, workflow: str = "cinematic", duration: int = 20,
               language: str = "bn", format: str = "9:16",
               verified_facts: str = "") -> dict[str, Any]:
    brief = _clean(brief)
    if len(brief) < 8:
        raise ValueError("Please describe the video idea in at least 8 characters.")
    if workflow not in PRESETS:
        raise ValueError("workflow must be cinematic or shohorfly")
    if not 5 <= int(duration) <= 120:
        raise ValueError("duration must be between 5 and 120 seconds")
    if language not in ("bn", "en", "banglish"):
        raise ValueError("language must be bn, en, or banglish")
    if format not in ("9:16", "16:9", "1:1"):
        raise ValueError("format must be 9:16, 16:9, or 1:1")

    beats = PRESETS[workflow]["beats"]
    count = min(len(beats), max(3, round(int(duration) / 4)))
    selected = beats[:count]
    # Distribute integer durations exactly across the requested total.
    base, remainder = divmod(int(duration), count)
    scenes = []
    cursor = 0
    for index, (beat, direction) in enumerate(selected, 1):
        length = base + (1 if index <= remainder else 0)
        end = cursor + length
        scenes.append({
            "id": f"scene-{index:02d}",
            "start": cursor,
            "end": end,
            "duration": length,
            "beat": beat,
            "source": "",
            "footage_prompt": (
                f"{direction} Subject/idea: {brief}. "
                "Photorealistic, natural movement, coherent geography, "
                "cinematic composition, realistic lighting, no generated text or logos."
            ),
            "camera_direction": "Specify shot size, camera movement, lens feel, lighting, and continuity.",
            "voiceover_draft": "",
            "overlay": {
                "text": "",
                "position": "lower-third",
                "animation": "rise",
                "font_size": 58,
            },
            "sfx": [],
        })
        cursor = end

    return {
        "project": {"brief": brief, "workflow": workflow, "preset": PRESETS[workflow]["label"]},
        "format": format,
        "fps": 30,
        "language": "bn" if language == "banglish" else language,
        "duration": int(duration),
        "verified_facts": _clean(verified_facts),
        "scenes": scenes,
        "music": None,
        "production_notes": [
            "Replace every empty source field with an uploaded video/image asset path before rendering.",
            "Record or generate voiceover separately and add its file path to the relevant scene.",
            "For ShohorFly, verify package price, dates, inclusions, hotel and visa statements before publishing.",
            "Footage prompts are editable prompts for an external video model; this planner does not generate footage.",
        ],
    }
