"""The language of a video or audio lesson: fixed labels, subtitle track and transcription."""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path

LABELS_FILE = Path(__file__).resolve().parents[1] / "remotion" / "src" / "style" / "labels.json"
DEFAULT_LANGUAGE = "pt"
OTHER_LABELS = "en"  # drawn when the lesson's language has no labels
SUBTITLE_CODES = {"pt": "por", "en": "eng", "es": "spa"}  # ISO 639-2, which the subtitle track needs
_CODE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")


@cache
def _labelled() -> frozenset[str]:
    return frozenset(json.loads(LABELS_FILE.read_text(encoding="utf-8")))


def validate_language(script: dict) -> list[str]:
    if "language" in script and not (isinstance(script["language"], str) and _CODE.fullmatch(script["language"])):
        return ["language must be a code such as pt-BR, en or es"]
    return []


def lesson_language(script: dict) -> str:
    """The primary code of ``language``; an older script tells it through ``subtitle_language``."""

    if script.get("language"):
        return script["language"].split("-")[0].lower()
    subtitles = script.get("subtitle_language")
    if not subtitles:
        return DEFAULT_LANGUAGE
    return next((code for code, name in SUBTITLE_CODES.items() if name == subtitles), subtitles)


def label_language(script: dict) -> str:
    """The language of the fixed texts of the frame (a key of ``labels.json``)."""

    language = lesson_language(script)
    return language if language in _labelled() else OTHER_LABELS


def subtitle_code(script: dict) -> str:
    return script.get("subtitle_language") or SUBTITLE_CODES.get(lesson_language(script), "und")


def heard_language(script: dict) -> str | None:
    """What to tell the transcriber: Portuguese, or ``None`` to let it detect any other language."""

    language = lesson_language(script)
    return language if language == DEFAULT_LANGUAGE else None


def language_warnings(script: dict) -> list[str]:
    language = lesson_language(script)
    if language in _labelled():
        return []
    return [f"the frame has no labels in {language!r}; they are drawn in English"]
