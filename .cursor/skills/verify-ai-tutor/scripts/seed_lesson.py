#!/usr/bin/env python3
"""Verification scaffolding: add an unworked topic and planned lesson."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: seed_lesson.py <study_root> <repo_root>", file=sys.stderr)
        return 1
    study_root = Path(sys.argv[1])
    repo_root = Path(sys.argv[2])
    sys.path.insert(0, str(repo_root))
    from scripts.state_io import atomic_update_json
    from scripts.validate_study import validate_study

    def add_curriculum(state: dict) -> dict:
        topics = state.setdefault("topics", [])
        lessons = state.setdefault("lessons", [])
        if not any(item.get("topic_id") == "topic_funcoes" for item in topics if isinstance(item, dict)):
            topics.append({
                "topic_id": "topic_funcoes",
                "name": "Funções",
                "mastery": 0,
                "retention": "unknown",
                "status": "not_started",
                "last_practice": None,
                "evidence_ids": [],
            })
        if not any(item.get("lesson_id") == "lesson_funcoes" for item in lessons if isinstance(item, dict)):
            lessons.append({
                "lesson_id": "lesson_funcoes",
                "topic_id": "topic_funcoes",
                "status": "planned",
                "session_ids": [],
            })
        return state

    atomic_update_json(study_root / ".ai-tutor" / "state.json", add_curriculum)
    errors = validate_study(study_root)
    if errors:
        print("SEED LESSON: FAIL")
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    state = json.loads((study_root / ".ai-tutor" / "state.json").read_text(encoding="utf-8"))
    print("SEED LESSON: PASS topic_funcoes lesson_funcoes")
    print(json.dumps({
        "topics": [item.get("topic_id") for item in state.get("topics", [])],
        "lessons": [item.get("lesson_id") for item in state.get("lessons", [])],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
