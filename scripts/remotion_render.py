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
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    from scripts.editorial_scenes import DEFAULT_THEME
    from scripts.ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events
except ModuleNotFoundError:  # direct execution, also under ``python -I``
    from editorial_scenes import DEFAULT_THEME
    from ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events

AUDIO_FILE = "lesson-audio.wav"
INSTALL_FILES = ("package.json", "package-lock.json", "tsconfig.json")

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


# ---------------------------------------------------------------------------
# The project in the studio (needs Node; every command is a list, never a shell line)
# ---------------------------------------------------------------------------

def project_ready(project: Path | None) -> bool:
    return project is not None and (project / "node_modules" / "remotion" / "package.json").is_file()


def _tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        raise RuntimeError(f"{name} was not found on PATH; install Node.js 18 or newer")
    return found


def remotion_command(project: Path, *args: str) -> list[str]:
    """``npx remotion <args>``; ``npx`` is resolved on PATH (``npx.cmd`` on Windows)."""

    return [_tool("npx"), "remotion", *args]


def sync_project(project: Path, custom: list[tuple[str, Path]] = ()) -> None:
    """Replace ``project/src`` with the skill's copy; ``node_modules`` is never touched."""

    source = PROJECT_SOURCE / "src"
    target = project / "src"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    shutil.copy2(PROJECT_SOURCE / "tsconfig.json", project / "tsconfig.json")


def install_project(project: Path, *, download_ok: bool, runner=subprocess.run) -> None:
    """Copy the pinned project into the studio and run ``npm ci`` (downloads packages from npm)."""

    if not download_ok:
        raise ValueError("installing downloads packages from npm; pass --download-ok after the learner agrees")
    project.mkdir(parents=True, exist_ok=True)
    for name in INSTALL_FILES:
        shutil.copy2(PROJECT_SOURCE / name, project / name)
    sync_project(project)
    runner([_tool("npm"), "ci"], cwd=project, check=True)


def choose_renderer(requested: str, project: Path | None) -> str:
    """``auto`` takes Remotion when the studio project is installed and ``npx`` exists, else Pillow."""

    ready = project_ready(project) and shutil.which("npx") is not None
    if requested == "remotion" and not ready:
        raise SystemExit(f"VIDEO: FAIL - the Remotion project is not installed at {project}; "
                         "run install-remotion --project <dir> --download-ok, or pass --renderer pillow")
    if requested == "auto":
        return "remotion" if ready else "pillow"
    return requested


def render_remotion(script: dict, script_path: Path, audio_dir: Path, out: Path, project: Path,
                    runner=subprocess.run) -> float:
    """Draw the lesson with Remotion, join it with the speech and add the subtitle track. Returns seconds."""

    try:
        from scripts.video_lesson import add_subtitles, build_timeline, format_srt, join_speech, write_speech
    except ModuleNotFoundError:  # direct execution
        from video_lesson import add_subtitles, build_timeline, format_srt, join_speech, write_speech

    speech = join_speech(script, audio_dir)
    sync_project(project)
    (project / "public").mkdir(parents=True, exist_ok=True)
    write_speech(speech, project / "public" / AUDIO_FILE)
    props = build_props(script, speech.step_seconds, audio_file=AUDIO_FILE)
    timeline = build_timeline(speech.seconds)
    total = timeline[-1][2]
    out.parent.mkdir(parents=True, exist_ok=True)
    subtitles = out.with_suffix(".srt")
    subtitles.write_text(format_srt([step["say"] for scene in script["scenes"] for step in scene["steps"]],
                                    timeline), encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        props_file = Path(tmp) / "props.json"
        props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
        plain = Path(tmp) / "plain.mp4"
        runner(remotion_command(project, "render", "src/index.ts", "Lesson", str(plain), f"--props={props_file}",
                                "--codec=h264", "--crf=18", "--log=error"), cwd=project, check=True)
        add_subtitles(plain, subtitles, out, script.get("subtitle_language", "por"), runner=runner)
    return total
