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
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

try:
    import fcntl
except ModuleNotFoundError:  # Windows
    fcntl = None
    import msvcrt

try:
    import scripts.editorial_scenes as editorial_scenes
    from scripts.code_colors import code_lines_of, line_tokens
    from scripts.editorial_scenes import DEFAULT_THEME, check_custom_files
    from scripts.ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events
    from scripts.lesson_language import label_language, subtitle_code
    from scripts.story import TEMPLATE, is_story, schedule
    from scripts.story_sound import write_sounds
    from scripts.video_finish import CRF, normalize_speech
except ModuleNotFoundError:  # direct execution, also under ``python -I``
    import editorial_scenes
    from code_colors import code_lines_of, line_tokens
    from editorial_scenes import DEFAULT_THEME, check_custom_files
    from ide_scene import DEADLINE_SHARE, initial_screen, quantize, step_events
    from lesson_language import label_language, subtitle_code
    from story import TEMPLATE, is_story, schedule
    from story_sound import write_sounds
    from video_finish import CRF, normalize_speech

AUDIO_FILE = "lesson-audio.wav"
LOCK_FILE = ".render.lock"
TRANSITION_FRAMES = 12  # the scene fade in remotion/src/style/tokens.ts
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


def _add_tokens(fields: dict, kind: str) -> None:
    """Add the syntax colors to each file of a ``code`` or ``ide`` scene; without Pygments, none."""

    for file in [fields] if kind == "code" else fields["files"] if kind == "ide" else []:
        tokens = line_tokens(file["code"], file["language"])
        if tokens is not None:
            file["tokens"] = tokens


def _story_props(script: dict, scenes: list[dict]) -> dict:
    """What only the ``explainer`` template has: its pieces with their movements, its links and its sounds."""

    story, warnings = schedule(scenes)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    for piece in story["pieces"]:
        if piece["kind"] == "code":
            words = piece.pop("words")
            piece["tokens"] = [_story_tokens(line, words) for line in code_lines_of(piece.pop("text"), piece.pop("language"))]
    return {"template": TEMPLATE, "music": script.get("music", True), **story}


def _story_tokens(line: list, words: dict[str, str]) -> list:
    """The pieces of a line of code, where a word that the story already showed keeps its color."""

    tokens = []
    for kind, text in line:
        for part in re.split(r"(\w+)", text) if kind not in ("string", "comment") else [text]:
            if part:
                tokens.append((f"tone:{words[part]}" if part in words else kind, part))
    return tokens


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
        _add_tokens(fields, scene["type"])
        if scene["type"] == "clip":
            fields["clip_seconds"] = editorial_scenes.load_clips()[scene["clip"]]
        scenes.append({"number": number, "type": scene["type"], "scene": fields,
                       "start": steps[0]["start"], "end": steps[-1]["end"], "steps": steps})
    return {"fps": FPS, "width": WIDTH, "height": HEIGHT, "duration_frames": math.ceil(round(start * FPS, 6)),
            "audio": audio_file, "theme": script.get("theme", DEFAULT_THEME),
            "language": label_language(script), "title": script["title"],
            "ideas": list(script.get("ideas", [])), "path": list(script.get("path", [])),
            "style_version": style_version(), "scenes": scenes,
            **(_story_props(script, scenes) if is_story(script) else {})}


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


def custom_files(script: dict, script_path: Path) -> list[tuple[str, Path]]:
    """``("scene_NN", file)`` for every custom scene; ``component`` is relative to the script folder.

    The file checks of ``validate`` run again here (path inside the script folder, ``.tsx``, allowed
    imports), so a caller that skipped ``validate`` cannot copy an outside file into the project.
    """

    base = Path(script_path).resolve().parent
    errors, _ = check_custom_files(script, base, style_version())
    if errors:
        raise ValueError("custom scene files are not valid:\n" + "\n".join(f"- {e}" for e in errors))
    return [(f"scene_{number:02d}", base / scene["component"])
            for number, scene in enumerate(script["scenes"], 1) if scene["type"] == "custom"]


def _registry(custom: list[tuple[str, Path]]) -> str:
    """``src/custom/registry.ts``: scene key → the custom component copied for it."""

    lines = ['import type React from "react";', 'import type { CustomSceneProps } from "../style";']
    lines += [f'import Scene{key[-2:]} from "./{key}";' for key, _ in custom]
    entries = "".join(f'\n  "{key}": Scene{key[-2:]},' for key, _ in custom)
    lines += ["", "/** Written by scripts/remotion_render.py for each render; do not edit. */",
              f"export const custom: Record<string, React.FC<CustomSceneProps>> = {{{entries}\n}};", ""]
    return "\n".join(lines)


def outdated_packages(project: Path) -> list[str]:
    """Packages whose version in the studio project differs from the skill's (``sync_project`` copies only ``src``)."""

    installed = project / "package.json"
    if not installed.is_file():
        return []
    wanted = json.loads((PROJECT_SOURCE / "package.json").read_text(encoding="utf-8"))
    have = json.loads(installed.read_text(encoding="utf-8"))
    return sorted(name for group in ("dependencies", "devDependencies")
                  for name, version in wanted.get(group, {}).items()
                  if have.get(group, {}).get(name) != version)


def sync_project(project: Path, custom: list[tuple[str, Path]] = ()) -> None:
    """Replace ``project/src`` with the skill's copy plus this script's custom scenes; ``node_modules`` stays."""

    source = PROJECT_SOURCE / "src"
    target = project / "src"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    shutil.copy2(PROJECT_SOURCE / "tsconfig.json", project / "tsconfig.json")
    folder = target / "custom"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir()
    custom = list(custom)
    for key, file in custom:
        shutil.copy2(file, folder / f"{key}.tsx")
    (folder / "registry.ts").write_text(_registry(custom), encoding="utf-8")


@contextmanager
def studio_lock(project: Path):
    """Hold the studio project for one command; every render rewrites its ``src`` and ``public``.

    The operating system drops the lock when the process ends, so a killed render never blocks the studio.
    """

    with open(project / LOCK_FILE, "a+", encoding="utf-8") as handle:
        try:
            if fcntl:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            else:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except (BlockingIOError, PermissionError):
            raise RuntimeError(f"another render or install is using the studio project at {project}; "
                               "wait for it to finish and run this again") from None
        try:
            yield
        finally:
            if fcntl:
                fcntl.flock(handle, fcntl.LOCK_UN)
            else:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def install_project(project: Path, *, download_ok: bool, runner=subprocess.run) -> None:
    """Copy the pinned project into the studio, then download its packages and the browser Remotion draws with."""

    if not download_ok:
        raise ValueError("installing downloads packages from npm and Chrome Headless Shell; "
                         "pass --download-ok after the learner agrees")
    project.mkdir(parents=True, exist_ok=True)
    with studio_lock(project):
        for name in INSTALL_FILES:
            shutil.copy2(PROJECT_SOURCE / name, project / name)
        sync_project(project)
        runner([_tool("npm"), "ci"], cwd=project, check=True)
        # Without this, Remotion downloads the browser by itself in the middle of the first render.
        try:
            runner(remotion_command(project, "browser", "ensure"), cwd=project, check=True)
        except subprocess.CalledProcessError as error:
            raise RuntimeError("the packages are installed, but Chrome Headless Shell, which Remotion draws with, "
                               f"is not (exit code {error.returncode}); check the network and run this again") from None


def choose_renderer(requested: str, project: Path | None) -> str:
    """``auto`` takes Remotion when the studio project is installed and ``npx`` exists, else Pillow."""

    ready = project_ready(project) and shutil.which("npx") is not None
    if requested == "remotion" and not ready:
        raise SystemExit(f"VIDEO: FAIL - the Remotion project is not installed at {project}; "
                         "run install-remotion --project <dir> --download-ok, or pass --renderer pillow")
    if requested == "auto":
        return "remotion" if ready else "pillow"
    return requested


def _video_lesson():
    try:
        import scripts.video_lesson as video_lesson
    except ModuleNotFoundError:  # direct execution
        import video_lesson
    return video_lesson


def _prepare(script: dict, script_path: Path, audio_dir: Path, project: Path, runner=subprocess.run, *,
             normalize: bool = True):
    """Join the speech, refresh the studio project and put the audio in ``public``. Returns (speech, props).

    ``normalize`` brings the speech to the target loudness (``video_finish``); a still needs no sound.
    """

    stale = outdated_packages(project)
    if stale:
        raise RuntimeError(f"the studio project at {project} is from an older version of the skill "
                           f"({', '.join(stale)} missing or different); run install-remotion --project "
                           f"{project} --download-ok again")
    speech = _video_lesson().join_speech(script, audio_dir)
    sync_project(project, custom_files(script, script_path))
    public = project / "public"
    public.mkdir(parents=True, exist_ok=True)
    clips = sorted({scene["clip"] for scene in script["scenes"] if scene["type"] == "clip"})
    if clips:
        (public / "clips").mkdir(exist_ok=True)
        for name in clips:
            shutil.copy2(editorial_scenes.CLIPS_DIR / name, public / "clips" / name)
    if is_story(script):
        write_sounds(public / "sounds")
    if normalize:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "speech.wav"
            _video_lesson().write_speech(speech, raw)
            normalize_speech(raw, public / AUDIO_FILE, runner)
    else:
        _video_lesson().write_speech(speech, public / AUDIO_FILE)
    return speech, build_props(script, speech.step_seconds, audio_file=AUDIO_FILE)


def _write_props(props: dict, folder: Path) -> Path:
    path = folder / "props.json"
    path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    return path


def _check_custom(script: dict, props: dict, project: Path, runner) -> None:
    """Draw the last frame of each custom scene; a scene that fails stops here, before the long render."""

    with tempfile.TemporaryDirectory() as tmp:
        props_file = _write_props(props, Path(tmp))
        for number, scene in enumerate(script["scenes"], 1):
            if scene["type"] != "custom":
                continue
            last = props["scenes"][number - 1]["steps"][-1]["id"]
            still = Path(tmp) / f"scene_{number:02d}.png"
            result = runner(remotion_command(project, "still", "src/index.ts", "Lesson", str(still),
                                             f"--props={props_file}", f"--frame={step_frame(props, last)}",
                                             "--log=error"),
                            cwd=project, check=False, capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
            if result.returncode != 0:
                output = (result.stderr or "").strip() or (result.stdout or "")
                tail = "\n".join(output.strip().splitlines()[-20:])
                raise RuntimeError(f"scene {number} (custom: {scene['component']}) failed:\n{tail}")


def preflight_custom(script: dict, script_path: Path, audio_dir: Path, project: Path,
                     runner=subprocess.run) -> None:
    """Check every custom scene with one still before the full render; raises ``RuntimeError`` naming the scene."""

    with studio_lock(project):
        _, props = _prepare(script, script_path, audio_dir, project, runner, normalize=False)
        _check_custom(script, props, project, runner)


def render_remotion(script: dict, script_path: Path, audio_dir: Path, out: Path, project: Path,
                    runner=subprocess.run, *, concurrency: str | None = None) -> float:
    """Draw the lesson with Remotion, join it with the speech and add the subtitle track. Returns seconds.

    ``concurrency`` (a number, or a share like ``50%``) is how many frames Remotion draws at once;
    without it Remotion picks its own default.
    """

    video_lesson = _video_lesson()
    with studio_lock(project):
        speech, props = _prepare(script, script_path, audio_dir, project, runner)
        _check_custom(script, props, project, runner)
        timeline = video_lesson.build_timeline(speech.seconds)
        total = timeline[-1][2]
        out.parent.mkdir(parents=True, exist_ok=True)
        subtitles = out.with_suffix(".srt")
        says = [step["say"] for scene in script["scenes"] for step in scene["steps"]]
        subtitles.write_text(video_lesson.format_srt(says, timeline), encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            props_file = _write_props(props, Path(tmp))
            plain = Path(tmp) / "plain.mp4"
            extra = [f"--concurrency={concurrency}"] if concurrency else []
            runner(remotion_command(project, "render", "src/index.ts", "Lesson", str(plain), f"--props={props_file}",
                                    "--codec=h264", f"--crf={CRF}", "--pixel-format=yuv420p", "--color-space=bt709",
                                    *extra, "--log=error"),
                   cwd=project, check=True)
            video_lesson.add_subtitles(plain, subtitles, out, subtitle_code(script), runner=runner)
    return total


# ---------------------------------------------------------------------------
# Director tools: one frame of a step, and a contact sheet of a finished video
# ---------------------------------------------------------------------------

def step_frame(props: dict, step_id: str, at: str = "end") -> int:
    """``start``: the step's first frame after the scene fade; ``end``: its last frame."""

    fps = props["fps"]
    steps = [step for scene in props["scenes"] for step in scene["steps"]]
    for step in steps:
        if step["id"] == step_id:
            first = round(step["start"] * fps)
            last = min(round(step["end"] * fps), props["duration_frames"]) - 1
            if at == "start":
                return min(first + TRANSITION_FRAMES, last)
            if at == "end":
                return last
            raise ValueError(f"at must be start or end, not {at!r}")
    raise ValueError(f"unknown step {step_id!r}; the steps are {', '.join(step['id'] for step in steps)}")


def render_still(script: dict, script_path: Path, audio_dir: Path, project: Path, step_id: str, out_png: Path,
                 at: str = "end", runner=subprocess.run) -> Path:
    """Draw one frame of a step (at its start or end) as a PNG, to look at before the full render."""

    with studio_lock(project):
        _, props = _prepare(script, script_path, audio_dir, project, runner, normalize=False)
        frame = step_frame(props, step_id, at)
        out_png = Path(out_png).resolve()
        out_png.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            props_file = _write_props(props, Path(tmp))
            runner(remotion_command(project, "still", "src/index.ts", "Lesson", str(out_png), f"--props={props_file}",
                                    f"--frame={frame}", "--log=error"), cwd=project, check=True)
    return out_png


def contact_sheet(video: Path, out_png: Path, count: int = 9, runner=subprocess.run) -> Path:
    """``count`` evenly spaced frames of ``video`` in a grid three wide, each 640 px wide."""

    probe = runner(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1",
                    str(video)], capture_output=True, text=True, check=True)
    duration = float(probe.stdout.strip())
    gap = duration / count
    # Frames from gap/2 on, each at least `gap` seconds after the last one kept.
    # Commas inside a filter expression are escaped for ffmpeg as "\,".
    select = f"select=gte(t\\,{gap / 2:.3f})*(isnan(prev_selected_t)+gte(t-prev_selected_t\\,{gap:.3f}))"
    rows = math.ceil(count / 3)
    runner(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"{select},scale=640:-1,tile=3x{rows}",
            "-fps_mode", "passthrough", "-frames:v", "1", str(out_png)], check=True)
    return out_png
