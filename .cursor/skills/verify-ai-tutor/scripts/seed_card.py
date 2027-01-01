#!/usr/bin/env python3
"""Verification scaffolding: add one unreviewed card."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: seed_card.py <study_root> <repo_root>", file=sys.stderr)
        return 1
    study_root = Path(sys.argv[1])
    repo_root = Path(sys.argv[2])
    sys.path.insert(0, str(repo_root))
    from scripts.state_io import atomic_update_json
    from scripts.validate_study import validate_study

    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    def add_card(cards: dict) -> dict:
        deck = cards.setdefault("cards", [])
        if not any(item.get("card_id") == "card_funcoes" for item in deck if isinstance(item, dict)):
            deck.append({
                "card_id": "card_funcoes",
                "topic_id": None,
                "lesson_id": None,
                "source_ids": [],
                "front": "O que uma função devolve quando não há return?",
                "back": "None",
                "created_at": now,
                "updated_at": now,
                "due_at": None,
                "difficulty": "medium",
                "spaced_repetition_step": 0,
                "interval_days": 0,
                "review_count": 0,
                "objective_correctness": None,
                "last_result": None,
                "confidence": None,
                "status": "new",
            })
        return cards

    atomic_update_json(study_root / ".ai-tutor" / "cards.json", add_card)
    errors = validate_study(study_root)
    if errors:
        print("SEED CARD: FAIL")
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    payload = json.loads((study_root / ".ai-tutor" / "cards.json").read_text(encoding="utf-8"))
    print("SEED CARD: PASS card_funcoes")
    print(json.dumps(payload.get("cards", []), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
