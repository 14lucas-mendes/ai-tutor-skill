#!/usr/bin/env python3
"""The fields of the lesson frame ("sala de aula num PC"): validation and fit warnings.

Every field is optional, so an older script stays valid. A wrong new field is an
error; something an older script already has that may not fit the stage is only a
warning. Standard library only.

- top of the script: ``ideas`` (the lesson's ideas, listed on the chalkboard) and
  ``path`` (the breadcrumb in the header);
- scene: ``chalkboard`` (label, headline, current idea and the box at its foot) and
  ``key`` (the key sentence in the bottom band, with one marked piece);
- step of a ``code`` or ``ide`` scene: ``run`` (execution state), ``vars``, ``stack``,
  ``exception`` and ``notes`` (annotations tied to a piece of a line).
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from scripts.editorial_scenes import stage_warnings
except ModuleNotFoundError:  # direct execution
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from editorial_scenes import stage_warnings

TONES = ("here", "ok", "error", "attention", "interface")
BOX_KINDS = ("question", "analogy", "think")
SHAPES = ("circle", "underline", "arrow", "note")
CODE_SCENES = ("code", "ide")
STEP_FIELDS = ("run", "vars", "stack", "exception", "notes")
TOOL_FIELDS = ("vars", "stack", "exception")

# Characters that fit each box at the font size of the spec (px of 1080p), chosen so that every
# field at its limit still fits with all the others (checked with a still of a script at the limits):
# the chalkboard is 744 px tall inside, the tools panel 752.
MAX_PATH, MAX_PATH_ITEM = 3, 12
MAX_IDEAS, MAX_IDEA = 5, 24
MAX_LABEL, MAX_HEADLINE, MAX_BOX_TEXT, MAX_KEY = 18, 40, 64, 90
MAX_VARS, MAX_VAR_SCOPES, MAX_VAR_NAME, MAX_VAR_VALUE, MAX_VAR_SCOPE = 5, 2, 10, 10, 18
MAX_STACK, MAX_STACK_ITEM = 3, 18
MAX_EXCEPTION_TYPE, MAX_EXCEPTION_MESSAGE = 18, 60
MAX_NOTES, MAX_NOTE_TEXT = 3, 28
MAX_CONDITION = 24
# Lines the editor shows at once (EDITOR_LINES in remotion/src/style/editor.tsx).
EDITOR_LINES = 10
# Code characters per line in the editor (30 px Geist Mono, 18 px per character).
CODE_COLUMNS_TOOLS, CODE_COLUMNS_WIDE = 48, 68


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _short(value: object, limit: int) -> bool:
    return _is_text(value) and len(value) <= limit


def _is_line(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _scenes(script: dict) -> list[tuple[int, dict]]:
    return [(n, s) for n, s in enumerate(script.get("scenes") or [], 1) if isinstance(s, dict)]


def _steps(scene: dict) -> list[dict]:
    steps = scene.get("steps")
    return [s for s in steps if isinstance(s, dict)] if isinstance(steps, list) else []


def uses_frame_fields(script: dict) -> bool:
    """True when the script has any field only the frame draws."""

    if "ideas" in script or "path" in script:
        return True
    for _, scene in _scenes(script):
        if "chalkboard" in scene or "key" in scene:
            return True
        if any(field in step for step in _steps(scene) for field in STEP_FIELDS):
            return True
    return False


def has_tools(scene: dict) -> bool:
    """A code scene shows the tools panel when any step has vars, stack or exception."""

    return scene.get("type") in CODE_SCENES and any(
        field in step for step in _steps(scene) for field in TOOL_FIELDS)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _validate_top(script: dict, errors: list[str]) -> None:
    if "path" in script:
        path = script["path"]
        if not isinstance(path, list) or not 1 <= len(path) <= MAX_PATH \
                or not all(_short(item, MAX_PATH_ITEM) for item in path):
            errors.append(f"path must list 1 to {MAX_PATH} texts of up to {MAX_PATH_ITEM} characters")
    if "ideas" in script:
        ideas = script["ideas"]
        if not isinstance(ideas, list) or not 1 <= len(ideas) <= MAX_IDEAS \
                or not all(_short(item, MAX_IDEA) for item in ideas):
            errors.append(f"ideas must list 1 to {MAX_IDEAS} texts of up to {MAX_IDEA} characters")


def _validate_chalkboard(board: object, ideas: object, where: str, errors: list[str]) -> None:
    if not isinstance(board, dict):
        errors.append(f"{where}: chalkboard must be an object")
        return
    label = board.get("label")
    if label is not None and (not _short(label, MAX_LABEL) or label != label.upper()):
        errors.append(f"{where}: chalkboard.label must be upper-case text of up to {MAX_LABEL} characters")
    headline = board.get("headline")
    if headline is not None and not _short(headline, MAX_HEADLINE):
        errors.append(f"{where}: chalkboard.headline must be text of up to {MAX_HEADLINE} characters")
    if "idea" in board:
        idea = board["idea"]
        if not isinstance(ideas, list) or not ideas:
            errors.append(f"{where}: chalkboard.idea needs ideas at the top of the script")
        elif not _is_line(idea) or not 1 <= idea <= len(ideas):
            errors.append(f"{where}: chalkboard.idea must be between 1 and {len(ideas)}")
    if "box" in board:
        box = board["box"]
        if not isinstance(box, dict):
            errors.append(f"{where}: chalkboard.box must be an object")
            return
        if box.get("kind") not in BOX_KINDS:
            errors.append(f"{where}: chalkboard.box.kind must be one of {list(BOX_KINDS)}")
        if not _short(box.get("text"), MAX_BOX_TEXT):
            errors.append(f"{where}: chalkboard.box.text must be text of up to {MAX_BOX_TEXT} characters")


def _validate_key(key: object, where: str, errors: list[str]) -> None:
    if not isinstance(key, dict):
        errors.append(f"{where}: key must be an object")
        return
    text = key.get("text")
    if not _short(text, MAX_KEY):
        errors.append(f"{where}: key.text must be text of up to {MAX_KEY} characters")
        return
    if "mark" in key and (not _is_text(key["mark"]) or key["mark"] not in text):
        errors.append(f"{where}: key.mark must be a piece of key.text")
    if "tone" in key and key["tone"] not in TONES:
        errors.append(f"{where}: key.tone must be one of {list(TONES)}")


def _code_files(scene: dict) -> dict[str, list[str]] | None:
    """Lines of each file of a code scene, or None when the scene itself is invalid."""

    if scene.get("type") == "code":
        code = scene.get("code")
        return {"": code.split("\n")} if _is_text(code) else None
    files = scene.get("files")
    if not isinstance(files, list) or not files or not all(
            isinstance(f, dict) and _is_text(f.get("name")) and _is_text(f.get("code")) for f in files):
        return None
    return {f["name"]: f["code"].split("\n") for f in files}


def _step_lines(scene: dict, files: dict[str, list[str]], active: str, step: dict, typed: int) -> tuple[list[str], int]:
    """The lines of the step's file and how many of them the step shows (in an ide, the lines typed so far)."""

    lines = files[active]
    if scene.get("type") == "code":
        visible = step.get("visible", len(lines))
        return lines, visible if _is_line(visible) and 1 <= visible <= len(lines) else len(lines)
    return lines, typed


def _marked_lines(step: dict) -> list[int]:
    """Every line a step draws something on: run state, conditions, skipped lines, highlight and notes."""

    run = step.get("run") if isinstance(step.get("run"), dict) else {}
    marks = [run.get(field) for field in ("line", "error_line", "cause_line")]
    marks += list(run.get("skipped") or []) if isinstance(run.get("skipped"), list) else []
    marks += [c.get("line") for c in run.get("conditions") or [] if isinstance(c, dict)] \
        if isinstance(run.get("conditions"), list) else []
    marks += list(step.get("highlight") or []) if isinstance(step.get("highlight"), list) else []
    marks += [n.get("line") for n in step.get("notes") or [] if isinstance(n, dict)] \
        if isinstance(step.get("notes"), list) else []
    return [line for line in marks if _is_line(line)]


def _validate_window(step: dict, at: str, errors: list[str]) -> None:
    """The editor scrolls to show the marked lines; they must fit in its window, or some are never drawn."""

    marks = _marked_lines(step)
    if marks and max(marks) - min(marks) >= EDITOR_LINES:
        errors.append(f"{at}: marked lines {min(marks)} to {max(marks)} do not fit the editor's {EDITOR_LINES} lines; "
                      "split the step")


def _validate_run(run: object, visible: int, at: str, errors: list[str]) -> None:
    if not isinstance(run, dict):
        errors.append(f"{at}: run must be an object")
        return

    def in_file(value: object) -> bool:
        return _is_line(value) and 1 <= value <= visible

    for field in ("line", "error_line", "cause_line"):
        if field in run and not in_file(run[field]):
            errors.append(f"{at}: run.{field} must be a visible line, 1 to {visible}")
    skipped = run.get("skipped", [])
    if not isinstance(skipped, list) or not all(in_file(line) for line in skipped):
        errors.append(f"{at}: run.skipped must list visible lines, 1 to {visible}")
    conditions = run.get("conditions", [])
    if not isinstance(conditions, list) or not all(
            isinstance(c, dict) and in_file(c.get("line")) and _short(c.get("text"), MAX_CONDITION)
            and isinstance(c.get("value"), bool) for c in conditions):
        errors.append(f"{at}: run.conditions must list {{line, text (up to {MAX_CONDITION} characters), "
                      f"value true or false}} on visible lines")


def _validate_tools(step: dict, at: str, errors: list[str]) -> None:
    if "vars" in step:
        rows = step["vars"]
        if not isinstance(rows, list) or len(rows) > MAX_VARS or not all(
                isinstance(r, dict) and _short(r.get("scope"), MAX_VAR_SCOPE) and _short(r.get("name"), MAX_VAR_NAME)
                and _short(r.get("value"), MAX_VAR_VALUE) for r in rows):
            errors.append(f"{at}: vars must list up to {MAX_VARS} {{scope (up to {MAX_VAR_SCOPE}), "
                          f"name (up to {MAX_VAR_NAME}), value (up to {MAX_VAR_VALUE} characters)}}")
        elif len({r["scope"] for r in rows}) > MAX_VAR_SCOPES:
            errors.append(f"{at}: vars may use up to {MAX_VAR_SCOPES} scopes (the caller and the current call)")
    if "stack" in step:
        stack = step["stack"]
        if not isinstance(stack, list) or not 1 <= len(stack) <= MAX_STACK \
                or not all(_short(item, MAX_STACK_ITEM) for item in stack):
            errors.append(f"{at}: stack must list 1 to {MAX_STACK} calls of up to {MAX_STACK_ITEM} characters")
    if "exception" in step:
        exc = step["exception"]
        if not isinstance(exc, dict) or not _short(exc.get("type"), MAX_EXCEPTION_TYPE) \
                or not _short(exc.get("message"), MAX_EXCEPTION_MESSAGE):
            errors.append(f"{at}: exception needs type (up to {MAX_EXCEPTION_TYPE}) and "
                          f"message (up to {MAX_EXCEPTION_MESSAGE} characters)")


def _validate_notes(notes: object, lines: list[str], visible: int, at: str, errors: list[str]) -> None:
    if not isinstance(notes, list) or not 1 <= len(notes) <= MAX_NOTES:
        errors.append(f"{at}: notes must list 1 to {MAX_NOTES} annotations")
        return
    for index, note in enumerate(notes, 1):
        where = f"{at}: notes[{index}]"
        if not isinstance(note, dict):
            errors.append(f"{where} must be an object")
            continue
        if note.get("shape") not in SHAPES:
            errors.append(f"{where}.shape must be one of {list(SHAPES)}")
        text = note.get("text")
        if (note.get("shape") == "note" or text is not None) and not _short(text, MAX_NOTE_TEXT):
            errors.append(f"{where}.text must be text of up to {MAX_NOTE_TEXT} characters (required in a note)")
        line, mark = note.get("line"), note.get("mark")
        if not _is_line(line) or not 1 <= line <= visible:
            errors.append(f"{where}.line must be a visible line, 1 to {visible}")
            continue
        if not _is_text(mark):
            errors.append(f"{where}.mark must be a piece of line {line}")
            continue
        count = lines[line - 1].count(mark)
        if count != 1:
            found = "is not in" if count == 0 else f"appears {count} times in"
            errors.append(f"{where}.mark {mark!r} {found} line {line}; it must appear exactly once")


def _validate_steps(scene: dict, where: str, errors: list[str]) -> None:
    kind = scene.get("type")
    files = _code_files(scene) if kind in CODE_SCENES else None
    active = next(iter(files)) if files else ""
    typed = dict.fromkeys(files or {}, 0)
    for index, step in enumerate(_steps(scene), 1):
        at = f"{where} step {index}"
        if files and kind == "ide":
            if step.get("file") in files:
                active = step["file"]
            for key in ("type", "show"):
                if _is_line(step.get(key)):
                    typed[active] = max(typed[active], step[key])
        present = [field for field in STEP_FIELDS if field in step]
        if not present:
            continue
        if kind not in CODE_SCENES:
            errors.append(f"{at}: {', '.join(present)} only work in code and ide scenes")
            continue
        if files is None:
            continue  # the scene's own errors are already reported
        lines, visible = _step_lines(scene, files, active, step, typed[active])
        _validate_window(step, at, errors)
        if "run" in step:
            _validate_run(step["run"], visible, at, errors)
        _validate_tools(step, at, errors)
        if "notes" in step:
            _validate_notes(step["notes"], lines, visible, at, errors)


def validate_frame_fields(script: dict, errors: list[str]) -> None:
    """Append every problem of the frame fields of ``script`` to ``errors``."""

    _validate_top(script, errors)
    ideas = script.get("ideas")
    for number, scene in _scenes(script):
        where = f"scene {number}"
        if "chalkboard" in scene:
            _validate_chalkboard(scene["chalkboard"], ideas, where, errors)
        if "key" in scene:
            _validate_key(scene["key"], where, errors)
        _validate_steps(scene, where, errors)


# ---------------------------------------------------------------------------
# Fit warnings
# ---------------------------------------------------------------------------

def frame_warnings(script: dict) -> list[str]:
    """What a valid script has that may not fit the stage of the frame. Never an error."""

    warnings: list[str] = stage_warnings(script)
    for number, scene in _scenes(script):
        if scene.get("type") not in CODE_SCENES:
            continue
        files = _code_files(scene)
        if not files:
            continue
        columns = CODE_COLUMNS_TOOLS if has_tools(scene) else CODE_COLUMNS_WIDE
        panel = "with the tools panel" if has_tools(scene) else "on the wide stage"
        for name, lines in files.items():
            for line_number, line in enumerate(lines, 1):
                if len(line) > columns:
                    file = f" {name}" if name else ""
                    warnings.append(f"scene {number}{file} line {line_number} has {len(line)} characters; "
                                    f"{panel} the editor fits {columns}, so it may be cut")
    return warnings
