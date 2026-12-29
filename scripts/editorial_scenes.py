"""Validation of the editorial scene catalog drawn by the Remotion renderer.

Standard library only. The five types here (``data``, ``terminal``, ``board``,
``custom`` and ``clip``) exist only in the Remotion renderer; the Pillow renderer draws
the seven older types. Any element shown in a step may carry ``at``: a piece of
that step's narration, so the element appears when the voice reaches it.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

EDITORIAL_TYPES = {"data", "terminal", "board", "custom", "clip"}
REMOTION_TYPES = EDITORIAL_TYPES | {"story"}  # the story scenes are validated together, in story.py
# Fixed clips shipped with the skill (rendered once, for example in Blender; never on the learner's machine).
CLIPS_DIR = Path(__file__).resolve().parents[1] / "remotion" / "public" / "clips"
CLIP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.mp4$")
THEMES = {"programacao"}
DEFAULT_THEME = "programacao"
IMPORT_ALLOWLIST = ("react", "remotion", "../style")
TERMINAL_KINDS = ("cmd", "out", "err")

MAX_ROWS = 8
MAX_KEY = 24
MAX_VALUE = 28
MAX_STAT_VALUE = 6
MAX_STAT_LABEL = 28
MAX_TERMINAL_LINE = 90
MAX_BLOCK_NAME = 12
MAX_BLOCK_VALUE = 10
# Fit on screen (1280x720 layout, Geist Mono is 0.6 em wide); numbers from the scene layouts.
MAX_ROW_TEXT = 40          # key + value in the 500 px data card
MAX_DATA_NAME = 16
MAX_LABEL = 28
MAX_NOTE = 56
STAT_WIDTH = 600           # from x=640 to the right margin
DATA_TERMINAL_COLUMNS, DATA_TERMINAL_ROWS = 60, 5
MAX_CWD = 16
MAX_CHIPS = 4
MAX_CHIP_LABEL, MAX_CHIP_TEXT, MAX_CHIP_CODE = 14, 32, 34
MAX_FIELDS, MAX_FIELD = 5, 14


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _short_text(value: object, limit: int) -> bool:
    return _is_text(value) and len(value) <= limit


def _steps(scene: dict) -> list[dict]:
    return [step for step in scene.get("steps") or [] if isinstance(step, dict)]


def _terminal_lines(lines: object, where: str, errors: list[str]) -> None:
    if not isinstance(lines, list) or not lines:
        errors.append(f"{where}: terminal must be a non-empty list of lines")
        return
    for line in lines:
        kinds = [kind for kind in TERMINAL_KINDS if isinstance(line, dict) and kind in line]
        if len(kinds) != 1 or not isinstance(line[kinds[0]], str):
            errors.append(f"{where}: each terminal line needs exactly one of {list(TERMINAL_KINDS)}")
        elif len(line[kinds[0]]) > MAX_TERMINAL_LINE:
            errors.append(f"{where}: terminal lines have at most {MAX_TERMINAL_LINE} characters")


def _stat_width(stat: dict) -> float:
    """Pixels the big number and its label column take (value at 104 px, label at 21, detail at 15)."""

    text = max(len(stat.get("label", "")) * 0.6 * 21, len(stat.get("detail", "")) * 0.6 * 15)
    return len(stat["value"]) * 0.6 * 104 + 24 + text


def _terminal_rows(lines: list, columns: int) -> int:
    rows = 0
    for line in lines:
        if isinstance(line, dict):
            for kind in TERMINAL_KINDS:
                if isinstance(line.get(kind), str):
                    rows += max(1, math.ceil((len(line[kind]) + (4 if kind == "cmd" else 0)) / columns))
    return rows


def _validate_data(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    if not _short_text(scene.get("name"), MAX_DATA_NAME):
        errors.append(f"{where}: name is text of at most {MAX_DATA_NAME} characters")
    if "label" in scene and not _short_text(scene["label"], MAX_LABEL):
        errors.append(f"{where}: label is text of at most {MAX_LABEL} characters")
    total = 0
    terminal_rows = 0
    for index, step in enumerate(steps, 1):
        at = f"{where} step {index}"
        rows = step.get("rows", [])
        if not isinstance(rows, list):
            errors.append(f"{at}: rows must be a list")
            rows = []
        for row in rows:
            if not isinstance(row, dict) or not _short_text(row.get("key"), MAX_KEY):
                errors.append(f"{at}: each row needs a key of at most {MAX_KEY} characters")
            elif not isinstance(row.get("value"), str) or len(row["value"]) > MAX_VALUE:
                errors.append(f"{at}: each row value is text of at most {MAX_VALUE} characters")
            elif len(row["key"]) + len(row["value"]) > MAX_ROW_TEXT:
                errors.append(f"{at}: each row's key and value together have at most {MAX_ROW_TEXT} characters")
            elif not isinstance(row.get("error", False), bool):
                errors.append(f"{at}: row error must be true or false")
        total += len(rows)
        note = step.get("note")
        if note is not None and (not isinstance(note, dict) or not _short_text(note.get("text"), MAX_NOTE)):
            errors.append(f"{at}: note needs text of at most {MAX_NOTE} characters")
        if "terminal" in step:
            _terminal_lines(step["terminal"], at, errors)
            if isinstance(step["terminal"], list):
                terminal_rows += _terminal_rows(step["terminal"], DATA_TERMINAL_COLUMNS)
        stat = step.get("stat")
        if stat is not None:
            if not isinstance(stat, dict) or not _short_text(stat.get("value"), MAX_STAT_VALUE):
                errors.append(f"{at}: stat value is text of at most {MAX_STAT_VALUE} characters")
            elif not _short_text(stat.get("label"), MAX_STAT_LABEL):
                errors.append(f"{at}: stat label is text of at most {MAX_STAT_LABEL} characters")
            elif "detail" in stat and not isinstance(stat["detail"], str):
                errors.append(f"{at}: stat detail must be text")
            elif _stat_width(stat) > STAT_WIDTH:
                errors.append(f"{at}: stat is too wide for the screen; shorten its value, label or detail")
    if total > MAX_ROWS:
        errors.append(f"{where}: rows are limited to {MAX_ROWS} in a scene")
    if terminal_rows > DATA_TERMINAL_ROWS:
        errors.append(f"{where}: the terminal shows {DATA_TERMINAL_ROWS} rows of {DATA_TERMINAL_COLUMNS} characters;"
                      f" these lines need {terminal_rows} rows")


# The same places on the stage of the frame (px of 1080p, Geist Mono 0.6 em wide). Passing only these
# warns: the older limits above stay the errors, so scripts written before the frame stay valid.
STAGE_ROW_TEXT = 34                       # key (with its quotes) + value at 24 px in the 600 px data card
STAGE_DATA_TERMINAL_COLUMNS = 46          # 22 px in the right column of the data scene
STAGE_STAT_WIDTH = 656                    # the right column of the data scene


def _stage_stat_width(stat: dict) -> float:
    """Pixels of the stat on the stage: value at 96 px, label at 24 and detail at 21."""

    text = max(len(stat.get("label", "")) * 0.6 * 24, len(stat.get("detail", "")) * 0.6 * 21)
    return len(stat["value"]) * 0.6 * 96 + 24 + text


def stage_warnings(script: dict) -> list[str]:
    """What a valid editorial scene has that may not fit the stage of the frame. Never an error."""

    warnings: list[str] = []
    for number, scene in enumerate(script.get("scenes") or [], 1):
        if not isinstance(scene, dict) or scene.get("type") != "data":
            continue
        rows = 0
        for index, step in enumerate(_steps(scene), 1):
            at = f"scene {number} step {index}"
            for row in step.get("rows") or []:
                length = len(row["key"]) + len(row["value"])
                if length > STAGE_ROW_TEXT:
                    warnings.append(f"{at}: row {row['key']!r} has {length} characters; the stage fits "
                                    f"{STAGE_ROW_TEXT}, so it may be cut")
            if isinstance(step.get("terminal"), list):
                rows += _terminal_rows(step["terminal"], STAGE_DATA_TERMINAL_COLUMNS)
            stat = step.get("stat")
            if isinstance(stat, dict) and _stage_stat_width(stat) > STAGE_STAT_WIDTH:
                warnings.append(f"{at}: stat may not fit the stage; shorten its value, label or detail")
        if rows > DATA_TERMINAL_ROWS:
            warnings.append(f"scene {number}: the terminal on the stage shows {DATA_TERMINAL_ROWS} rows of "
                            f"{STAGE_DATA_TERMINAL_COLUMNS} characters; these lines need {rows}, so the first scroll away")
    return warnings


def _validate_terminal(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    if "cwd" in scene and not _short_text(scene["cwd"], MAX_CWD):
        errors.append(f"{where}: cwd is text of at most {MAX_CWD} characters")
    for index, step in enumerate(steps, 1):
        at = f"{where} step {index}"
        if "terminal" in step:
            _terminal_lines(step["terminal"], at, errors)
        if not isinstance(step.get("clear_terminal", False), bool):
            errors.append(f"{at}: clear_terminal must be true or false")


def _validate_board(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    blocks = scene.get("blocks")
    if not isinstance(blocks, list) or not 2 <= len(blocks) <= 4 or not all(isinstance(b, dict) for b in blocks):
        errors.append(f"{where}: blocks must list 2 to 4 blocks")
        return
    ids = [block.get("id") for block in blocks]
    if not all(_is_text(i) for i in ids) or len(set(ids)) != len(ids):
        errors.append(f"{where}: each block needs a unique id")
        return
    classes = [block for block in blocks if block.get("role") == "class"]
    if len(classes) != 1:
        errors.append(f"{where}: a board has exactly one class block")
        return
    model = classes[0]
    fields = model.get("fields")
    if not isinstance(fields, list) or not fields or not all(_is_text(f) for f in fields):
        errors.append(f"{where}: the class block needs a non-empty list of fields")
        return
    if len(fields) > MAX_FIELDS or any(len(f) > MAX_FIELD for f in fields):
        errors.append(f"{where}: the class has at most {MAX_FIELDS} fields of at most {MAX_FIELD} characters")
    known: dict[str, list[str]] = {}
    for block in blocks:
        label = f"{where} block {block['id']}"
        if not _short_text(block.get("name"), MAX_BLOCK_NAME):
            errors.append(f"{label}: name is text of at most {MAX_BLOCK_NAME} characters")
        if block is model:
            known[block["id"]] = list(fields)
            continue
        if block.get("role") != "object":
            errors.append(f"{label}: role must be class or object")
            continue
        if block.get("from") != model["id"]:
            errors.append(f"{label}: from must name the class block {model['id']!r}")
        values = block.get("values")
        if not isinstance(values, list) or not all(isinstance(v, list) and len(v) == 2 for v in values):
            errors.append(f"{label}: values must list [field, value] pairs")
            continue
        if [v[0] for v in values] != fields:
            errors.append(f"{label}: value fields must be the class fields, in order")
        if not all(isinstance(v[1], str) and len(v[1]) <= MAX_BLOCK_VALUE for v in values):
            errors.append(f"{label}: each value is text of at most {MAX_BLOCK_VALUE} characters")
        known[block["id"]] = [v[0] for v in values]

    shown: set[str] = set()
    chip_count = 0
    for index, step in enumerate(steps, 1):
        at = f"{where} step {index}"
        show = step.get("show", [])
        if not isinstance(show, list):
            errors.append(f"{at}: show must be a list of block ids")
            show = []
        for item in show:
            block_id = item.get("id") if isinstance(item, dict) else item
            if block_id not in known:
                errors.append(f"{at}: show names an unknown block {block_id!r}")
                continue
            if block_id != model["id"] and model["id"] not in shown:
                errors.append(f"{at}: object {block_id!r} is shown before its class")
            shown.add(block_id)
        highlight = step.get("highlight")
        if highlight is not None:
            if (not isinstance(highlight, dict) or highlight.get("id") not in known
                    or highlight.get("field") not in known[highlight.get("id")]):
                errors.append(f"{at}: highlight needs a known block id and one of its fields")
        chips = step.get("chips", [])
        if not isinstance(chips, list) or not all(
                isinstance(c, dict) and _is_text(c.get("label")) and _is_text(c.get("text"))
                and isinstance(c.get("code", ""), str) for c in chips):
            errors.append(f"{at}: each chip needs label and text, and an optional code")
        elif not all(len(c["label"]) <= MAX_CHIP_LABEL and len(c["text"]) <= MAX_CHIP_TEXT
                     and len(c.get("code", "")) <= MAX_CHIP_CODE for c in chips):
            errors.append(f"{at}: a chip label, text and code have at most {MAX_CHIP_LABEL}, {MAX_CHIP_TEXT} and "
                          f"{MAX_CHIP_CODE} characters")
        else:
            chip_count += len(chips)
    if chip_count > MAX_CHIPS:
        errors.append(f"{where}: a board has at most {MAX_CHIPS} chips")


def _validate_custom(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    component = scene.get("component")
    if not _is_text(component) or not component.endswith(".tsx"):
        errors.append(f"{where}: component must be the path of a .tsx file")
    if not _is_text(scene.get("style_version")):
        errors.append(f"{where}: style_version must name the style version the scene was written for")
    if "props" in scene and not isinstance(scene["props"], dict):
        errors.append(f"{where}: props must be an object")


def load_clips() -> dict[str, float]:
    """``file -> seconds`` from ``clips.json`` in ``CLIPS_DIR``; names with a path or another extension are left out."""

    manifest = CLIPS_DIR / "clips.json"
    if not manifest.is_file():
        return {}
    clips = {}
    for entry in json.loads(manifest.read_text(encoding="utf-8")).get("clips", []):
        if not isinstance(entry, dict):
            continue
        name, seconds = entry.get("file"), entry.get("seconds")
        if isinstance(name, str) and CLIP_NAME.match(name) and isinstance(seconds, (int, float)) and seconds > 0:
            clips[name] = float(seconds)
    return clips


def _validate_clip(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    clip = scene.get("clip")
    clips = load_clips()
    if not _is_text(clip) or clip not in clips:
        available = ", ".join(sorted(clips)) or "none yet"
        errors.append(f"{where}: clip must be a file listed in remotion/public/clips/clips.json (available: {available})")
    elif not (CLIPS_DIR / clip).is_file():
        errors.append(f"{where}: clip {clip} is listed in clips.json but the file is missing")


_VALIDATORS = {"data": _validate_data, "terminal": _validate_terminal, "board": _validate_board,
               "custom": _validate_custom, "clip": _validate_clip}


def validate_editorial_scene(scene: dict, where: str, steps: list[dict], errors: list[str]) -> None:
    """Append the problems of one editorial scene (``data``, ``terminal``, ``board``, ``custom`` or ``clip``)."""

    _VALIDATORS[scene["type"]](scene, where, steps, errors)


def _cues(value: object) -> list[object]:
    """Every ``at`` value in a step, at any depth (the narration itself excluded)."""

    found: list[object] = []
    if isinstance(value, dict):
        if "at" in value:
            found.append(value["at"])
        for key, item in value.items():
            if key not in ("at", "say"):
                found.extend(_cues(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_cues(item))
    return found


def validate_cues(script: dict, errors: list[str]) -> None:
    """Each ``at`` must be a piece of its own step's narration."""

    for number, scene in enumerate(script.get("scenes") or [], 1):
        if not isinstance(scene, dict):
            continue
        for index, step in enumerate(_steps(scene), 1):
            say = step.get("say") if isinstance(step.get("say"), str) else ""
            for cue in _cues(step):
                if not _is_text(cue) or cue not in say:
                    errors.append(f"scene {number} step {index}: at {cue!r} is not in the narration")


def validate_theme(script: dict, errors: list[str]) -> None:
    if "theme" in script and script["theme"] not in THEMES:
        errors.append(f"theme must be one of {sorted(THEMES)}")


# Module names after ``from`` (import/export ... from "x") and in side-effect imports (import "x").
_IMPORT_FROM = re.compile(r"""\b(?:import|export)\b[^;]*?\bfrom\s*["']([^"']+)["']""", re.S)
_IMPORT_BARE = re.compile(r"""\bimport\s*["']([^"']+)["']""")
_FORBIDDEN_CALLS = re.compile(r"\b(require|fetch|import)\s*\(")


def _is_absolute(component: str) -> bool:
    return PurePosixPath(component).is_absolute() or PureWindowsPath(component).is_absolute() \
        or bool(PureWindowsPath(component).drive)


def check_custom_files(script: dict, base: Path, current_style: str) -> tuple[list[str], list[str]]:
    """Errors and warnings of the ``custom`` scene files, read from ``base`` (the script folder).

    A custom scene must be a ``.tsx`` file inside ``base`` that imports only from ``react``,
    ``remotion`` and ``../style`` and calls neither ``require``, ``fetch`` nor ``import()``. A scene
    written for another style version only warns: it may still draw well.
    """

    errors: list[str] = []
    warnings: list[str] = []
    root = base.resolve()
    for number, scene in enumerate(script.get("scenes") or [], 1):
        if not isinstance(scene, dict) or scene.get("type") != "custom":
            continue
        where = f"scene {number}"
        component = scene.get("component")
        if not _is_text(component):
            errors.append(f"{where}: component must be the path of a .tsx file")
            continue
        if _is_absolute(component):
            errors.append(f"{where}: component must be a path relative to the script folder")
            continue
        path = (root / component).resolve()
        if not path.is_relative_to(root):
            errors.append(f"{where}: component must stay inside the script folder")
            continue
        if path.suffix != ".tsx":
            errors.append(f"{where}: component must be a .tsx file")
            continue
        if not path.is_file():
            errors.append(f"{where}: component file not found: {component}")
            continue
        source = path.read_text(encoding="utf-8")
        modules = _IMPORT_FROM.findall(source) + _IMPORT_BARE.findall(source)
        for module in sorted(set(modules) - set(IMPORT_ALLOWLIST)):
            errors.append(f"{where}: import from {module!r} is not allowed; use {', '.join(IMPORT_ALLOWLIST)}")
        for call in sorted(set(_FORBIDDEN_CALLS.findall(source))):
            errors.append(f"{where}: {call}( is not allowed in a custom scene")
        version = scene.get("style_version")
        if _is_text(version) and version != current_style:
            warnings.append(f"{where}: written for style {version}, current is {current_style}")
    return errors, warnings


def needs_remotion(script: dict) -> list[str]:
    """Scenes that only the Remotion renderer draws, as messages."""

    return [f"scene {number} ({scene['type']}) needs the Remotion renderer"
            for number, scene in enumerate(script.get("scenes") or [], 1)
            if isinstance(scene, dict) and scene.get("type") in REMOTION_TYPES]
