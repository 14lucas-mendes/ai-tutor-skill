"""Remotion renderer for video lessons: the Python side.

Standard library only. Python stays the owner of the script, the speech and
the timeline; the Remotion project in ``remotion/`` (installed in the studio)
only draws. This module turns a script and its speech lengths into the props
the project reads, copies the project into the studio and runs ``npx remotion``.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import math
from pathlib import Path

try:
    from scripts.editorial_scenes import DEFAULT_THEME
    from scripts.ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events
except ModuleNotFoundError:  # direct execution, also under ``python -I``
    from editorial_scenes import DEFAULT_THEME
    from ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events

SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT_SOURCE = SKILL_ROOT / "remotion"
STYLE_VERSION_FILE = PROJECT_SOURCE / "package.json"
FPS, WIDTH, HEIGHT = 30, 1920, 1080


def style_version() -> str:
    """Version of the style pieces (``remotion/package.json``); custom scenes record it."""

    return json.loads(STYLE_VERSION_FILE.read_text(encoding="utf-8"))["version"]


def cue_seconds(say: str, at: str, speech: float) -> float:
    """Seconds into the step where ``at`` is spoken: its share of the text, at most 75% of the speech."""

    share = say.index(at) / len(say) if say else 0.0
    return min(share, DEADLINE_SHARE) * speech


def _with_cues(value: object, say: str, speech: float) -> object:
    """A copy where every object with ``at`` also has ``at_s`` (seconds into the step)."""

    if isinstance(value, dict):
        item = {key: _with_cues(child, say, speech) for key, child in value.items()}
        if isinstance(value.get("at"), str):
            item["at_s"] = round(cue_seconds(say, value["at"], speech), 4)
        return item
    if isinstance(value, list):
        return [_with_cues(child, say, speech) for child in value]
    return value


def _ide_shots(scene: dict, step_list: list[tuple[dict, float, float]]) -> list[list[dict]]:
    """Screens of an ``ide`` scene per step, as ``{"t", "screen"}`` with ``t`` from the step start."""

    shots_per_step = []
    screen = initial_screen(scene)
    for step, speech, total in step_list:
        events, _ = step_events(scene, screen, step, speech, total)
        screen = dataclasses.replace(events[-1][1], cursor_on=True)
        shots, t = [], 0.0
        for shot, seconds in quantize(events, total, FPS):
            shots.append({"t": round(t, 4), "screen": dataclasses.asdict(shot)})
            t += seconds
        shots_per_step.append(shots)
    return shots_per_step


def build_props(script: dict, step_seconds: dict[str, tuple[float, float]], *, audio_file: str) -> dict:
    """Everything the Remotion project needs to draw the lesson, with absolute times in seconds."""

    scenes, start = [], 0.0
    for number, scene in enumerate(script["scenes"], 1):
        timed = []
        for index, step in enumerate(scene["steps"], 1):
            speech, total = step_seconds[f"s{number:02d}_p{index:02d}"]
            timed.append((step, speech, total))
        shots = _ide_shots(scene, timed) if scene["type"] == "ide" else None
        steps = []
        for index, (step, speech, total) in enumerate(timed, 1):
            item = {"id": f"s{number:02d}_p{index:02d}", "say": step["say"], "start": round(start, 4),
                    "speech": round(speech, 4), "end": round(start + total, 4),
                    "step": _with_cues(copy.deepcopy(step), step["say"], speech)}
            if shots is not None:
                item["shots"] = shots[index - 1]
            steps.append(item)
            start += total
        fields = {key: copy.deepcopy(value) for key, value in scene.items() if key != "steps"}
        scenes.append({"number": number, "type": scene["type"], "scene": fields,
                       "start": steps[0]["start"], "end": steps[-1]["end"], "steps": steps})
    return {"fps": FPS, "width": WIDTH, "height": HEIGHT, "duration_frames": math.ceil(round(start * FPS, 6)),
            "audio": audio_file, "theme": script.get("theme", DEFAULT_THEME), "title": script["title"],
            "style_version": style_version(), "scenes": scenes}
