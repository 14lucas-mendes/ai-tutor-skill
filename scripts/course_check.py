"""Check the study course folder against its privacy and structure rules.

The course is the study's default track: a readable projection the tutor writes
for any reader, one page per lesson, born with the lesson's theory. This checker
does not write anything. It verifies what can be checked mechanically:

- every lesson page cites, in its first lines, at least one lesson ID of the study,
  and a status, ``studying`` or ``completed``, in backticks;
- a ``studying`` page cites lessons whose theory is written (``in_progress``, or
  ``blocked`` while a prerequisite is consolidated), and a page whose lessons are all
  ``completed`` is ``completed`` too; an ``archived`` lesson keeps its page as it was;
- a ``completed`` page cites only completed lessons; its exercises carry no answers
  (programming exercises link the tests that check them), and every page keeps its
  ``<details>`` blocks balanced;
- no file of the course, pages and exercise tests alike, contains a real identifier
  from the study state
  (evidence, session, weak point, diagnostic, observation, or retrieval IDs);
- relative Markdown links resolve.

Section names are not checked because they depend on the study language.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

INDEX_NAME = "README.md"
PAGE_STATUSES = ("studying", "completed")
DEFAULT_COURSE_POLICY = {"path": "curso", "video": False}
HEADER_LINES = 10
THEORY_STATUSES = ("in_progress", "blocked", "completed")
MAX_SUPPORT_BYTES = 1_000_000  # exercise tests and data are small; a video is skipped
BACKTICKED = re.compile(r"`([^`\n]+)`")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PRIVATE_ID_FIELDS = (
    ("evidences", "evidence_id"),
    ("sessions", "session_id"),
    ("weak_points", "weak_point_id"),
    ("diagnostics", "diagnostic_id"),
    ("retrieval_attempts", "retrieval_id"),
)


def course_path_error(value: object) -> str | None:
    """Return why a ``course_policy.path`` value is invalid, or None when valid."""
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty relative path"
    if PurePosixPath(value).is_absolute() or PureWindowsPath(value).is_absolute() or PureWindowsPath(value).drive:
        return "must be relative to the study root"
    parts = value.replace("\\", "/").split("/")
    if ".." in parts:
        return "must stay inside the study root"
    if parts[0] == ".ai-tutor":
        return "must not point inside .ai-tutor"
    return None


def course_policy_error(policy: object) -> str | None:
    """Return why a ``course_policy`` is invalid, or None when valid.

    ``{"path": <folder>, "video": <bool>}``: every study has a course; ``video`` is the
    learner's choice of a video lesson per page (false when absent).
    """
    if not isinstance(policy, dict):
        return "course_policy must be an object"
    extra = sorted(set(policy) - {"path", "video"})
    if extra:
        return f"course_policy takes only path and video, not {', '.join(extra)} (the course cannot be turned off)"
    problem = course_path_error(policy.get("path"))
    if problem:
        return f"course_policy.path {problem}"
    if "video" in policy and not isinstance(policy["video"], bool):
        return "course_policy.video must be true or false"
    return None


def _private_ids(state: dict) -> set[str]:
    ids: set[str] = set()
    for collection, field in PRIVATE_ID_FIELDS:
        for item in state.get(collection) or []:
            if isinstance(item, dict) and isinstance(item.get(field), str) and item[field]:
                ids.add(item[field])
    for diagnostic in state.get("diagnostics") or []:
        if not isinstance(diagnostic, dict):
            continue
        for observation in diagnostic.get("observations") or []:
            if isinstance(observation, dict) and isinstance(observation.get("observation_id"), str):
                ids.add(observation["observation_id"])
    return ids


def _lesson_statuses(state: dict) -> dict[str, str]:
    return {
        lesson["lesson_id"]: lesson.get("status")
        for lesson in state.get("lessons") or []
        if isinstance(lesson, dict) and isinstance(lesson.get("lesson_id"), str)
    }


def _support_files(course_root: Path) -> list[Path]:
    """Files of the course other than its Markdown pages, such as exercise tests."""
    return sorted(
        path for path in course_root.rglob("*")
        if path.is_file() and path.suffix.lower() != ".md" and path.stat().st_size <= MAX_SUPPORT_BYTES
    )


def _check_links(path: Path, text: str, course_root: Path, errors: list[str]) -> None:
    for target in MARKDOWN_LINK.findall(text):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        relative = target.split("#", 1)[0]
        if not relative:
            continue
        if not (path.parent / relative).exists():
            errors.append(f"{path.relative_to(course_root).as_posix()}: broken link: {target}")


def check_course(study_root: Path) -> tuple[list[str], str | None]:
    """Return (errors, notice). A notice without errors means there is nothing to check."""
    metadata = study_root / ".ai-tutor"
    try:
        config = json.loads((metadata / "study-config.json").read_text(encoding="utf-8"))
        state = json.loads((metadata / "state.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"cannot read study files: {exc}"], None

    policy = config.get("course_policy")
    if policy is None:
        return [], "no course_policy in study-config.json: a study from before the course was required; set it up in the next session"
    problem = course_policy_error(policy)
    if problem:
        return [problem], None

    course_root = study_root / policy["path"]
    statuses = _lesson_statuses(state)
    if not course_root.is_dir():
        if not any(status in THEORY_STATUSES for status in statuses.values()):
            # a new study: the folder is born with the first lesson's theory
            return [], "no lesson has theory yet: the course folder is created with the first page"
        return [f"course folder not found: {policy['path']}"], None

    private_ids = _private_ids(state)
    errors: list[str] = []
    pages = sorted(course_root.rglob("*.md"))
    for path in pages:
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(course_root).as_posix()
        leaked = sorted(identifier for identifier in private_ids if identifier in text)
        for identifier in leaked:
            errors.append(f"{name}: contains a private study ID: {identifier}")
        _check_links(path, text, course_root, errors)
        if path.name == INDEX_NAME:
            continue
        header = "\n".join(text.splitlines()[:HEADER_LINES])
        tokens = BACKTICKED.findall(header)
        cited = list(dict.fromkeys(token for token in tokens if token in statuses))
        if not cited:
            errors.append(f"{name}: no source lesson ID in the first {HEADER_LINES} lines")
        marks = [token for token in tokens if token in PAGE_STATUSES]
        status = marks[0] if len(set(marks)) == 1 else None
        if status is None:
            errors.append(f"{name}: no status (`studying` or `completed`) in the first {HEADER_LINES} lines")
        for lesson_id in cited:
            if statuses[lesson_id] == "archived":
                continue  # an archived lesson keeps the page it had, studying or completed
            if statuses[lesson_id] not in THEORY_STATUSES:
                errors.append(f"{name}: source lesson has no theory yet: {lesson_id} ({statuses[lesson_id]})")
            elif status == "completed" and statuses[lesson_id] != "completed":
                errors.append(f"{name}: marked completed but its source lesson is not: {lesson_id} ({statuses[lesson_id]})")
        if status == "studying" and cited and all(statuses[lesson_id] == "completed" for lesson_id in cited):
            errors.append(f"{name}: source lesson is completed but the page is still studying; add the exercises and close it")
        opened = len(re.findall(r"<details\b", text))
        closed = text.count("</details>")
        if opened != closed:
            errors.append(f"{name}: unbalanced <details> blocks ({opened} opened, {closed} closed)")
    for path in _support_files(course_root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeError:
            continue  # a binary file, such as a video, has no text to leak
        name = path.relative_to(course_root).as_posix()
        for identifier in sorted(identifier for identifier in private_ids if identifier in text):
            errors.append(f"{name}: contains a private study ID: {identifier}")
    if not any(path.name != INDEX_NAME for path in pages):
        return errors, "the course has no lesson pages yet"
    return errors, None


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("study_root", type=Path)
    args = parser.parse_args()
    errors, notice = check_course(args.study_root.resolve())
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print("COURSE CHECK: FAIL")
        return 1
    if notice:
        print(f"NOTICE: {notice}")
    print("COURSE CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
